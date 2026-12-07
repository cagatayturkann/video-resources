"""Headless Blender 5.2.3 LTS (BLENDER_EEVEE) procedural 3D Titanic 5-compartment cutaway Short — v2 Lookdev.

Usage:
  blender --background --python build_titanic.py -- --stills 15,250,480,650,860
  blender --background --python build_titanic.py -- --render-anim
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy

HERE = Path(__file__).resolve().parent
TIMING_PATH = HERE / "short-timing.json"


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="", help="Comma-separated frame numbers to render as preview JPEGs")
    ap.add_argument("--render-anim", action="store_true", help="Render full frame sequence to JPEGs")
    ap.add_argument("--frame-range", default="", help="Optional start,end frame range for partial anim re-render")
    ap.add_argument("--samples", type=int, default=16, help="EEVEE TAA render samples")
    ap.add_argument("--out-dir", default="/tmp/ag-blender-titanic/frames", help="Output directory for anim frames")
    return ap.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_bsdf(bsdf, **kwargs):
    for k, v in kwargs.items():
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def make_mat(name, color, metallic=0.0, roughness=0.45, emission=None, emission_strength=0.0,
             transmission=0.0, alpha=1.0, ior=1.45, subsurface=0.0, coat=0.0, bump_scale=0.0, bump_strength=0.0):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(
        bsdf,
        **{
            "Base Color": (*color, 1.0),
            "Metallic": metallic,
            "Roughness": roughness,
            "IOR": ior,
            "Alpha": alpha,
            "Transmission Weight": transmission,
            "Subsurface Weight": subsurface,
            "Coat Weight": coat,
        },
    )
    if emission is not None and emission_strength > 0:
        set_bsdf(bsdf, **{"Emission Color": (*emission, 1.0), "Emission Strength": emission_strength})
    if bump_scale > 0 and bump_strength > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 7.0
        noise.inputs["Roughness"].default_value = 0.58
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.04
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if alpha < 1.0 or transmission > 0.0:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
    return mat


def make_ocean_mat():
    mat = bpy.data.materials.new("AtlanticOcean")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(
        bsdf,
        **{
            "Base Color": (0.006, 0.025, 0.055, 1.0),
            "Metallic": 0.12,
            "Roughness": 0.06,
            "IOR": 1.333,
            "Coat Weight": 0.85,
            "Coat Roughness": 0.04,
        },
    )
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].driver_add("default_value", 0).driver.expression = "frame * 0.032"
    mp.inputs["Location"].driver_add("default_value", 1).driver.expression = "frame * 0.015"

    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 2.6
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.6

    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.inputs["Scale"].default_value = 1.8
    w1.inputs["Distortion"].default_value = 6.0
    w1.inputs["Detail"].default_value = 4.0

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.45

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.15

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], w1.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], mix.inputs["A"])
    nt.links.new(w1.outputs["Fac"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_undersea_mat():
    """Rich deep-Atlantic cross-section backdrop: turquoise near surface -> dark abyss at bottom with caustic rays."""
    mat = bpy.data.materials.new("UnderSeaAbyss")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, **{"Roughness": 0.4, "Metallic": 0.0, "Emission Strength": 0.45})

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")

    # Vertical depth gradient (Generated Z: 1=top waterline, 0=deep abyss)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.002, 0.008, 0.022, 1.0)
    e1 = ramp.color_ramp.elements.new(0.55)
    e1.color = (0.006, 0.032, 0.072, 1.0)
    ramp.color_ramp.elements[2].position = 0.98
    ramp.color_ramp.elements[2].color = (0.015, 0.095, 0.185, 1.0)

    # Subtle animated underwater caustic streaks near top
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (14.0, 1.0, 2.2)
    mp.inputs["Location"].driver_add("default_value", 0).driver.expression = "frame * 0.015"
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 5.0
    caust_ramp = nt.nodes.new("ShaderNodeValToRGB")
    caust_ramp.color_ramp.elements[0].position = 0.56
    caust_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    caust_ramp.color_ramp.elements[1].position = 0.84
    caust_ramp.color_ramp.elements[1].color = (0.03, 0.16, 0.26, 1.0)

    # Mask caustics to upper half of ocean depth
    top_mask = nt.nodes.new("ShaderNodeMapRange")
    top_mask.inputs["From Min"].default_value = 0.45
    top_mask.inputs["From Max"].default_value = 0.98
    scale_v = nt.nodes.new("ShaderNodeVectorMath")
    scale_v.operation = "SCALE"

    add_col = nt.nodes.new("ShaderNodeMix")
    add_col.data_type = "RGBA"
    add_col.blend_type = "ADD"
    add_col.inputs["Factor"].default_value = 0.85

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], caust_ramp.inputs["Fac"])
    nt.links.new(sep.outputs["Z"], top_mask.inputs["Value"])
    nt.links.new(caust_ramp.outputs["Color"], scale_v.inputs[0])
    nt.links.new(top_mask.outputs["Result"], scale_v.inputs["Scale"])
    nt.links.new(ramp.outputs["Color"], add_col.inputs["A"])
    nt.links.new(scale_v.outputs["Vector"], add_col.inputs["B"])
    nt.links.new(add_col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(add_col.outputs["Result"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_comp_water_mat(name, critical=False):
    """Deep glowing glossy seawater inside compartments: dark bottom -> luminous turquoise surface + animated ripples."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(
        bsdf,
        **{
            "Roughness": 0.08,
            "Metallic": 0.05,
            "IOR": 1.333,
            "Transmission Weight": 0.0,
            "Alpha": 1.0,
            "Coat Weight": 0.75,
            "Emission Strength": 0.55 if not critical else 0.78,
        },
    )
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    if critical:
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.01, 0.16, 0.34, 1.0)
        e1 = ramp.color_ramp.elements.new(0.75)
        e1.color = (0.02, 0.52, 0.82, 1.0)
        ramp.color_ramp.elements[2].position = 0.97
        ramp.color_ramp.elements[2].color = (0.35, 0.92, 1.0, 1.0)
    else:
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.008, 0.11, 0.25, 1.0)
        e1 = ramp.color_ramp.elements.new(0.78)
        e1.color = (0.015, 0.38, 0.68, 1.0)
        ramp.color_ramp.elements[2].position = 0.97
        ramp.color_ramp.elements[2].color = (0.22, 0.80, 0.96, 1.0)

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].driver_add("default_value", 2).driver.expression = "frame * 0.06"
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.05

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


def make_waterfall_mat():
    mat = bpy.data.materials.new("SpillWaterfall")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(
        bsdf,
        **{
            "Roughness": 0.08,
            "Transmission Weight": 0.55,
            "Emission Strength": 1.35,
        },
    )
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.5, 2.2, 1.0)
    mp.inputs["Location"].driver_add("default_value", 1).driver.expression = "-frame * 0.20"

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 7.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.02, 0.42, 0.78, 1.0)
    ramp.color_ramp.elements[1].position = 0.70
    ramp.color_ramp.elements[1].color = (0.78, 0.96, 1.0, 1.0)

    alpha_ramp = nt.nodes.new("ShaderNodeValToRGB")
    alpha_ramp.color_ramp.elements[0].position = 0.20
    alpha_ramp.color_ramp.elements[0].color = (0.35, 0.35, 0.35, 1.0)
    alpha_ramp.color_ramp.elements[1].position = 0.65
    alpha_ramp.color_ramp.elements[1].color = (0.95, 0.95, 0.95, 1.0)

    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], alpha_ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(alpha_ramp.outputs["Color"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


def make_volumetric_smoke_mat():
    """True Blender EEVEE Principled Volume smoke plume (wispy soft drifting chimney smoke, zero hard spheres!)."""
    mat = bpy.data.materials.new("VolumetricSmoke")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.52, 0.60, 0.72, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.35

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Radial distance from plume centerline -> soft feathery edges
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    mp_grad = nt.nodes.new("ShaderNodeMapping")
    mp_grad.inputs["Location"].default_value = (-1.0, -1.0, -1.0)
    mp_grad.inputs["Scale"].default_value = (2.0, 2.0, 2.0)

    # Animated wispy 3D noise billowing aft
    mp_n = nt.nodes.new("ShaderNodeMapping")
    mp_n.inputs["Location"].driver_add("default_value", 0).driver.expression = "frame * 0.09"
    mp_n.inputs["Location"].driver_add("default_value", 2).driver.expression = "-frame * 0.04"
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.6
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.inputs[1].default_value = 0.95

    nt.links.new(tc.outputs["Generated"], mp_grad.inputs["Vector"])
    nt.links.new(mp_grad.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], mp_n.inputs["Vector"])
    nt.links.new(mp_n.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(grad.outputs["Fac"], mul.inputs[0])
    nt.links.new(ramp.outputs["Color"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], mul2.inputs[0])
    nt.links.new(mul2.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def make_iceberg_mat():
    mat = bpy.data.materials.new("GlacialIceberg")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(
        bsdf,
        **{
            "Base Color": (0.70, 0.88, 0.99, 1.0),
            "Roughness": 0.24,
            "Subsurface Weight": 0.65,
            "Coat Weight": 0.7,
            "Coat Roughness": 0.12,
            "Emission Color": (0.04, 0.18, 0.32, 1.0),
            "Emission Strength": 0.28,
        },
    )
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 1.6
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 8.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.55
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.18
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], mix.inputs["A"])
    nt.links.new(noise.outputs["Fac"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def setup_world(scene):
    world = bpy.data.worlds.new("AtlanticNight")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.color_ramp.elements[0].position = 0.0
    sky_ramp.color_ramp.elements[0].color = (0.010, 0.036, 0.075, 1.0)
    e_mid = sky_ramp.color_ramp.elements.new(0.18)
    e_mid.color = (0.004, 0.014, 0.038, 1.0)
    sky_ramp.color_ramp.elements[2].position = 0.65
    sky_ramp.color_ramp.elements[2].color = (0.001, 0.003, 0.010, 1.0)

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 240.0
    star_ramp = nt.nodes.new("ShaderNodeValToRGB")
    star_ramp.color_ramp.elements[0].position = 0.0
    star_ramp.color_ramp.elements[0].color = (0.95, 0.98, 1.0, 1.0)
    star_ramp.color_ramp.elements[1].position = 0.05
    star_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    above_mask = nt.nodes.new("ShaderNodeMapRange")
    above_mask.inputs["From Min"].default_value = 0.05
    above_mask.inputs["From Max"].default_value = 0.20
    star_fade = nt.nodes.new("ShaderNodeVectorMath")
    star_fade.operation = "SCALE"
    star_mul = nt.nodes.new("ShaderNodeMix")
    star_mul.data_type = "RGBA"
    star_mul.blend_type = "ADD"
    star_mul.inputs["Factor"].default_value = 1.0

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], sky_ramp.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], star_ramp.inputs["Fac"])
    nt.links.new(sep.outputs["Z"], above_mask.inputs["Value"])
    nt.links.new(star_ramp.outputs["Color"], star_fade.inputs[0])
    nt.links.new(above_mask.outputs["Result"], star_fade.inputs["Scale"])
    nt.links.new(sky_ramp.outputs["Color"], star_mul.inputs["A"])
    nt.links.new(star_fade.outputs["Vector"], star_mul.inputs["B"])
    nt.links.new(star_mul.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def half_beam(x):
    if x > 5.0:
        u = max(0.0, min(1.0, (x - 5.0) / 7.8))
        return 1.95 * (1.0 - u ** 1.65) + 0.03
    if x < -5.8:
        u = max(0.0, min(1.0, (-5.8 - x) / 6.8))
        return 1.95 * math.sqrt(max(0.0, 1.0 - u ** 1.9)) + 0.04
    return 1.95


def sheer_z(x):
    if x > 2.0:
        return 0.42 * ((x - 2.0) / 10.8) ** 2
    if x < -3.0:
        return 0.25 * ((-3.0 - x) / 9.6) ** 2
    return 0.0


def build_lofted_hull(parent, mats, cutaway_x0=-6.8, cutaway_x1=9.6):
    xs = [
        -12.5, -12.0, -11.2, -10.2, -9.0, -7.8, -6.8,
        -5.6, -4.4, -3.2, -2.0, -0.8, 0.4, 1.6, 2.8, 4.0, 5.2, 6.4, 7.6, 8.6, 9.6,
        10.5, 11.4, 12.2, 12.85,
    ]
    profile_t = [0.0, 0.14, 0.30, 0.48, 0.66, 0.84, 0.95, 1.0]

    def section_pts(x, side=1.0):
        b = half_beam(x)
        sz = sheer_z(x)
        keel_z = -2.18 + (0.65 if x < -11.4 else 0.0) + (0.45 if x > 12.1 else 0.0)
        top_z = 2.26 + sz
        pts = []
        for t in profile_t:
            z = keel_z + (top_z - keel_z) * t
            if t < 0.28:
                u = t / 0.28
                y = b * (0.28 + 0.68 * math.sin(u * math.pi * 0.5))
            else:
                flare = 1.0 + (0.08 * ((x - 6.0) / 6.8) * (t - 0.3) if x > 6.0 else 0.0)
                y = b * min(1.06, (0.96 + 0.04 * t) * flare)
            pts.append((x, side * y, z))
        return pts

    def make_shell(name, x_list, side=1.0, flip=False):
        bm = bmesh.new()
        rings = [[bm.verts.new(p) for p in section_pts(x, side)] for x in x_list]
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(len(r0) - 1):
                verts = (r0[j], r1[j], r1[j + 1], r0[j + 1]) if not flip else (r0[j], r0[j + 1], r1[j + 1], r1[j])
                f = bm.faces.new(verts)
                f.smooth = True
                avg_z = sum(v.co.z for v in verts) / 4.0
                if avg_z < -0.02:
                    f.material_index = 0
                elif avg_z < 2.10:
                    f.material_index = 1
                else:
                    f.material_index = 2
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent = parent
        for m in (mats["hull_red"], mats["hull_black"], mats["gold_trim"]):
            obj.data.materials.append(m)
        sol = obj.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = 0.22
        sol.offset = -1.0 if side > 0 else 1.0
        sol.use_rim = True
        return obj

    make_shell("Hull_Port", xs, side=1.0, flip=False)
    make_shell("Hull_Starboard_Stern", [x for x in xs if x <= cutaway_x0 + 0.05], side=-1.0, flip=True)
    make_shell("Hull_Starboard_Bow", [x for x in xs if x >= cutaway_x1 - 0.05], side=-1.0, flip=True)

    bm = bmesh.new()
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i + 1]
        y0, y1 = half_beam(x0) * 0.32, half_beam(x1) * 0.32
        z0 = -2.18 + (0.65 if x0 < -11.4 else 0.0) + (0.45 if x0 > 12.1 else 0.0)
        z1 = -2.18 + (0.65 if x1 < -11.4 else 0.0) + (0.45 if x1 > 12.1 else 0.0)
        bm.faces.new([
            bm.verts.new((x0, -y0 if (x0 < cutaway_x0 or x0 > cutaway_x1) else -0.05, z0)),
            bm.verts.new((x1, -y1 if (x1 < cutaway_x0 or x1 > cutaway_x1) else -0.05, z1)),
            bm.verts.new((x1, y1, z1)),
            bm.verts.new((x0, y0, z0)),
        ])
    mesh = bpy.data.meshes.new("Hull_KeelPlate")
    bm.to_mesh(mesh)
    bm.free()
    keel = bpy.data.objects.new("Hull_KeelPlate", mesh)
    bpy.context.collection.objects.link(keel)
    keel.parent = parent
    keel.data.materials.append(mats["steel_dark"])
    keel.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.24


def add_box(name, loc, scale, mat, parent, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.parent = parent
    obj.data.materials.append(mat)
    if bevel > 0:
        bv = obj.modifiers.new("Bevel", "BEVEL")
        bv.width = bevel
        bv.segments = 2
    return obj


def add_cyl(name, loc, radius, depth, mat, parent, rot=(0, 0, 0), verts=28):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.parent = parent
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


def build_superstructure_and_details(parent, mats):
    add_box("Main_WeatherDeck", (-0.2, 0.55, 2.30), (22.6, 2.85, 0.16), mats["deck_wood"], parent, bevel=0.02)

    for name, z_val, mat in [
        ("Deck_G_Beam", -1.12, mats["steel_rib"]),
        ("Deck_F_Beam", -0.05, mats["steel_rib"]),
        ("Deck_D_Corridor", 1.66, mats["cabin_wall"]),
    ]:
        add_box(name, (1.4, 0.98, z_val), (16.4, 1.48, 0.08), mat, parent)

    # Glowing amber E-Deck cutoff beam (z = +1.05)
    add_box("EDeck_Limit_Beam", (1.4, -0.04, 1.05), (16.5, 0.14, 0.12), mats["edeck_amber"], parent, bevel=0.015)

    # Upper open corridor above bulkheads
    add_box("Corridor_Backwall", (1.4, 1.68, 1.64), (16.2, 0.12, 1.15), mats["cabin_wall"], parent)
    for i in range(11):
        cx = 8.4 - i * 1.45
        add_box(f"CabinFrame_{i}", (cx, 1.56, 1.62), (0.72, 0.06, 0.78), mats["steel_dark"], parent)
        add_box(f"CabinDoor_{i}", (cx, 1.54, 1.62), (0.58, 0.06, 0.64), mats["window_warm"], parent)

    # White Superstructure with crisp dark architectural deck shadow trims
    add_box("Super_Promenade", (-0.5, 0.32, 2.84), (13.8, 2.45, 0.96), mats["super_white"], parent, bevel=0.03)
    add_box("Trim_Mid", (-0.5, -0.91, 3.31), (13.85, 0.06, 0.07), mats["steel_dark"], parent)
    add_box("Super_BoatDeck", (-0.3, 0.34, 3.62), (11.2, 2.15, 0.68), mats["super_white"], parent, bevel=0.03)
    add_box("Trim_Top", (-0.3, -0.74, 3.95), (11.25, 0.06, 0.07), mats["steel_dark"], parent)
    add_box("Super_Bridge", (4.9, 0.34, 4.18), (1.35, 2.75, 0.52), mats["super_white"], parent, bevel=0.02)

    # Framed glowing promenade windows & portholes (jewel-like, never blown out)
    for i in range(28):
        px = 6.0 - i * 0.48
        add_box(f"PortFrame_{i}", (px, -0.91, 2.86), (0.26, 0.04, 0.30), mats["steel_dark"], parent)
        add_box(f"Porthole_{i}", (px, -0.93, 2.86), (0.18, 0.04, 0.22), mats["window_warm"], parent)
    for i in range(20):
        px = 4.9 - i * 0.54
        add_box(f"UpFrame_{i}", (px, -0.74, 3.64), (0.28, 0.04, 0.26), mats["steel_dark"], parent)
        add_box(f"UpperWin_{i}", (px, -0.76, 3.64), (0.20, 0.04, 0.19), mats["window_warm"], parent)

    # 16 White Lifeboats
    for i in range(8):
        lx = 4.2 - i * 1.25
        for side_y in (-0.72, 1.38):
            boat = add_cyl(f"Lifeboat_{i}_{side_y}", (lx, side_y, 4.08), 0.14, 0.76, mats["super_white"], parent,
                           rot=(0, math.pi / 2, 0), verts=14)
            boat.scale = (1.0, 0.75, 1.0)

    # 4 Iconic Raked Funnels + True Volumetric Smoke Plumes (Funnels 1-3 only!)
    funnel_xs = [3.6, 1.1, -1.4, -3.9]
    for idx, fx in enumerate(funnel_xs):
        fg = bpy.data.objects.new(f"Funnel_{idx+1}", None)
        bpy.context.collection.objects.link(fg)
        fg.parent = parent
        fg.location = (fx, 0.34, 4.00)
        fg.rotation_euler = (0.0, -0.12, 0.0)

        add_cyl(f"FunnelBody_{idx+1}", (0, 0, 1.15), 0.50, 2.35, mats["funnel_ochre"], fg)
        add_cyl(f"FunnelTop_{idx+1}", (0, 0, 2.28), 0.508, 0.52, mats["funnel_black"], fg)
        add_cyl(f"SteamPipe_{idx+1}", (0.52, 0, 1.12), 0.035, 2.2, mats["gold_trim"], fg, verts=10)

        # True Principled Volume smoke plume trailing smoothly aft from Funnels 1..3
        if idx < 3:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1.0, location=(fx - 2.6, 0.34, 7.65))
            plume = bpy.context.active_object
            plume.name = f"SmokePlume_{idx+1}"
            plume.parent = parent
            plume.scale = (3.4, 0.95, 1.45)
            plume.rotation_euler = (0.0, math.radians(-22), 0.0)
            plume.data.materials.append(mats["vol_smoke"])

    # Foremast & Mainmast + Crow's Nest + Steel Rigging
    for mx, name in [(7.6, "Foremast"), (-7.4, "Mainmast")]:
        add_cyl(name, (mx, 0.34, 5.2), 0.075, 5.9, mats["mast_wood"], parent, rot=(0, -0.09, 0), verts=14)
    add_cyl("CrowsNest", (7.82, 0.34, 5.35), 0.24, 0.32, mats["super_white"], parent, verts=16)

    # 3 Bronze Stern Propellers + Rudder
    add_box("Rudder", (-12.55, 0.0, -1.25), (0.55, 0.10, 1.45), mats["hull_red"], parent, bevel=0.02)
    for py, pz, r in [(0.0, -1.55, 0.44), (-0.75, -1.45, 0.50), (0.75, -1.45, 0.50)]:
        add_cyl(f"PropHub_{py}", (-11.9, py, pz), 0.13, 0.36, mats["bronze"], parent, rot=(0, math.pi / 2, 0), verts=14)
        for b in range(3):
            ang = b * (2 * math.pi / 3)
            blade = add_box(f"Blade_{py}_{b}", (-11.95, py + math.cos(ang) * r * 0.55, pz + math.sin(ang) * r * 0.55),
                            (0.06, r * 0.88, 0.23), mats["bronze"], parent, bevel=0.015)
            blade.rotation_euler = (ang, 0.35, 0.0)


def build_bulkheads_and_water(parent, mats):
    comp_bounds = [
        (7.2, 9.5),   # C1
        (5.0, 7.2),   # C2
        (2.8, 5.0),   # C3
        (0.6, 2.8),   # C4
        (-1.6, 0.6),  # C5
        (-3.8, -1.6), # C6
    ]
    bulkhead_xs = [9.5, 7.2, 5.0, 2.8, 0.6, -1.6, -3.8, -6.2]

    for idx, bx in enumerate(bulkhead_xs):
        is_56 = (idx == 5)
        mat = mats["bulkhead_crit"] if is_56 else mats["bulkhead_steel"]
        add_box(f"Bulkhead_{idx}", (bx, 0.84, -0.525), (0.16, 1.72, 3.15), mat, parent, bevel=0.015)
        add_box(f"BulkheadRib_{idx}", (bx, -0.02, -0.525), (0.20, 0.08, 3.15),
                mats["bulkhead_crit"] if is_56 else mats["steel_rib"], parent)

    for idx, (x0, x1) in enumerate(comp_bounds):
        cx = (x0 + x1) / 2.0
        bpy.ops.object.text_add(location=(cx, -0.14, -1.55), rotation=(math.pi / 2, 0.0, 0.0))
        txt = bpy.context.active_object
        txt.name = f"CompLabel_{idx+1}"
        txt.data.body = str(idx + 1)
        txt.data.size = 0.72
        txt.data.extrude = 0.04
        txt.data.align_x = "CENTER"
        txt.data.align_y = "CENTER"
        txt.parent = parent
        txt.data.materials.append(mats["label_crit"] if idx >= 4 else mats["label_num"])

    comp_waters = []
    for idx, (x0, x1) in enumerate(comp_bounds):
        w = (x1 - x0) - 0.22
        cx = (x0 + x1) / 2.0
        max_h = 3.18 if idx == 4 else 3.06
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= w
            v.co.y *= 1.52
            v.co.z = (v.co.z + 0.5) * 1.0
        mesh = bpy.data.meshes.new(f"Water_C{idx+1}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Water_C{idx+1}", mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent = parent
        obj.location = (cx, 0.82, -2.08)
        obj.scale = (1.0, 1.0, 0.001)
        obj.data.materials.append(mats["water_crit"] if idx >= 4 else mats["water_comp"])

        cap = add_box(f"WaterCap_C{idx+1}", (cx, 0.82, -2.06), (w, 1.54, 0.08), mats["water_foam"], parent)
        cap.hide_render = True
        cap.hide_viewport = True
        comp_waters.append((obj, cap, max_h))

    # Rich double-layered sculpted waterfall cascade spilling OVER Bulkhead 5/6 into C6
    waterfall_objs = []
    for layer_idx, (y_min, y_max, x_off, z_off) in enumerate([(0.06, 1.54, 0.0, 0.0), (0.18, 1.42, -0.14, 0.04)]):
        bm = bmesh.new()
        steps = 22
        uv_layer = bm.loops.layers.uv.new("UVMap")
        prev_pair = None
        for i in range(steps + 1):
            u = i / steps
            wx = -1.40 + x_off - u * 1.25
            wz = 1.12 + z_off + 0.14 * math.sin(u * math.pi * 0.5) - (u ** 2.05) * 3.22
            v0 = bm.verts.new((wx, y_min, wz))
            v1 = bm.verts.new((wx, y_max, wz))
            if prev_pair is not None:
                f = bm.faces.new((prev_pair[0], prev_pair[1], v1, v0))
                f.smooth = True
                for loop, uv in zip(f.loops, [(0, (i - 1) / steps), (1, (i - 1) / steps), (1, u), (0, u)]):
                    loop[uv_layer].uv = uv
            prev_pair = (v0, v1)
        wf_mesh = bpy.data.meshes.new(f"Waterfall_Arch_{layer_idx}")
        bm.to_mesh(wf_mesh)
        bm.free()
        wf = bpy.data.objects.new(f"Waterfall_Arch_{layer_idx}", wf_mesh)
        bpy.context.collection.objects.link(wf)
        wf.parent = parent
        wf.data.materials.append(mats["waterfall"])
        wf.scale = (1.0, 1.0, 0.001)
        wf.hide_render = True
        waterfall_objs.append(wf)

    # Fine elongated splash streaks (not big balls!)
    drops = []
    for i in range(18):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.055, location=(-1.6, 0.8, 1.1))
        d = bpy.context.active_object
        d.name = f"SpillSpray_{i}"
        d.parent = parent
        d.data.materials.append(mats["water_foam"])
        bpy.ops.object.shade_smooth()
        drops.append((d, i / 18.0, 0.16 + (i % 6) * 0.24))

    gash = add_box("Hull_Gash", (4.9, -0.10, -0.78), (8.9, 0.10, 0.16), mats["gash_glow"], parent, bevel=0.02)
    return comp_waters, waterfall_objs, drops, gash


def build_iceberg(mats):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=3.3)
    for v in bm.verts:
        x, y, z = v.co
        ridge = 1.0 + 0.28 * math.sin(x * 1.3 + y * 1.0) + 0.18 * math.cos(z * 1.8 - x * 0.9) + 0.09 * math.sin(x * 3.1 + z * 2.7)
        v.co.x = x * ridge * 1.15
        v.co.y = y * ridge * 0.92
        v.co.z = (z * 1.90 if z > 0 else z * 1.25) * ridge
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new("Iceberg")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Iceberg", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mats["iceberg"])
    return obj


def build_ocean(mats):
    # Seamless wide Atlantic ocean surface behind y = +0.55 (no jagged wing seams!)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=120, y_subdivisions=60, size=220, location=(0, 110.55, 0.0))
    sea_back = bpy.context.active_object
    sea_back.name = "Ocean_Back"
    sea_back.data.materials.append(mats["ocean"])
    bpy.ops.object.shade_smooth()

    # Deep Atlantic cross-section abyss backdrop spanning full width & depth below z = 0
    add_box("UnderSea_Abyss", (0, 1.95, -18.0), (260, 0.30, 36.0), mats["undersea"], None)
    # Crisp glowing cyan waterline across cutaway
    add_box("Waterline_Bar", (0.5, -0.22, 0.0), (32.0, 0.035, 0.045), mats["waterline"], None)


def setup_lights(ship_parent):
    # Cold Atlantic Moon Sun Key (balanced for rich moody contrast!)
    bpy.ops.object.light_add(type="SUN", location=(15, -20, 28))
    sun = bpy.context.active_object
    sun.name = "Moon_Sun"
    sun.data.energy = 1.85
    sun.data.color = (0.58, 0.80, 1.0)
    sun.data.angle = math.radians(4.0)
    sun.rotation_euler = (math.radians(48), math.radians(-12), math.radians(32))

    # Subtle Cool Ocean Fill from low-left
    bpy.ops.object.light_add(type="AREA", location=(-10, -18, 4))
    fill = bpy.context.active_object
    fill.name = "Cyan_Fill"
    fill.data.energy = 680
    fill.data.color = (0.24, 0.64, 0.98)
    fill.data.size = 16.0
    fill.rotation_euler = (math.radians(78), 0.0, math.radians(-28))

    # Dramatic Moonlight Rim separating funnels, masts & iceberg from dark starry sky
    bpy.ops.object.light_add(type="AREA", location=(4, 16, 13))
    rim = bpy.context.active_object
    rim.name = "Night_Rim"
    rim.data.energy = 1350
    rim.data.color = (0.45, 0.78, 1.0)
    rim.data.size = 18.0
    rim.rotation_euler = (math.radians(-62), 0.0, math.radians(170))

    # Warm Golden Interior Cutaway Lights (rich Teal & Orange balance)
    warm_lights = []
    for i, lx in enumerate([7.2, 2.5, -2.5, -6.5]):
        bpy.ops.object.light_add(type="AREA", location=(lx, -1.6, 1.75))
        wl = bpy.context.active_object
        wl.name = f"WarmCutaway_{i}"
        wl.parent = ship_parent
        wl.data.energy = 85
        wl.data.color = (1.0, 0.65, 0.28)
        wl.data.size = 2.8
        wl.rotation_euler = (math.radians(88), 0.0, 0.0)
        warm_lights.append((lx, wl))
    return warm_lights


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease_cubic(x):
    x = clamp01(x)
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def animate_scene(scene, timing, ship_pivot, iceberg, comp_waters, waterfall_objs, drops, gash,
                  warm_lights, cam, cam_target):
    fps = timing["fps"]
    total_frames = timing["total_frames"]
    beats = {b["id"]: (b["start"], b["end"]) for b in timing["beats"]}

    t1s, t1e = beats["b1_hook"]
    t2s, t2e = beats["b2_four_safe"]
    t3s, t3e = beats["b3_edeck_flaw"]
    t4s, t4e = beats["b4_spillover"]
    t5s, t5e = beats["b5_sinking"]
    dur = timing["duration"]

    scene.frame_start = 1
    scene.frame_end = total_frames

    # 5 Smooth Camera Beats synced 1-to-1 to narration
    cam_keys = [
        (0.0,        (15.2, -35.0,  6.0), ( 1.8, 0.3,  0.5)),  # Wide hero bow + iceberg + glowing cutaway
        (t1e,        ( 8.8, -28.0,  3.1), ( 3.8, 0.3,  0.1)),  # Glide into bow cutaway
        (t2e,        ( 3.2, -23.5,  1.8), ( 3.2, 0.3, -0.1)),  # Compartments 1-4 filling smoothly
        (t3s + 2.0,  ( 0.8, -19.5,  2.2), ( 0.4, 0.3,  0.8)),  # Rise to exposed E-Deck limit
        (t3e,        (-1.2, -17.2,  1.7), (-1.4, 0.3,  0.4)),  # Lock onto Bulkhead 5/6 top
        (t4e,        (-1.8, -16.8,  1.2), (-1.8, 0.3,  0.0)),  # Macro spillover waterfall into C6
        (t5s + 2.2,  (-1.8, -28.5,  4.0), (-2.0, 0.3,  0.2)),  # Pull back as bow plunges
        (dur,        (-3.2, -38.5,  6.2), (-2.2, 0.3,  0.3)),  # Centered dramatic stern + bronze propellers rising
    ]
    for t_sec, cpos, tpos in cam_keys:
        f = max(1, min(total_frames, int(round(t_sec * fps))))
        cam.location = cpos
        cam.keyframe_insert("location", frame=f)
        cam_target.location = tpos
        cam_target.keyframe_insert("location", frame=f)

    for obj in (cam, cam_target):
        if obj.animation_data and obj.animation_data.action:
            act = obj.animation_data.action
            fcurves = []
            if hasattr(act, "fcurves"):
                fcurves = list(act.fcurves)
            elif hasattr(act, "layers"):
                for layer in act.layers:
                    for strip in layer.strips:
                        for cb in getattr(strip, "channelbags", []):
                            fcurves.extend(cb.fcurves)
            for fc in fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"

    for f in range(1, total_frames + 1):
        t = (f - 1) / fps

        # Iceberg stays cleanly outside port outer hull (y >= 6.2, zero mesh clipping on any frame),
        # smoothly joining the existing background drift curve at t = 8.2 s (frame 247).
        if t < 8.2:
            u8 = t / 8.2
            ib_x = (14.4 * (1.0 - u8) + 13.4 * u8) - t * 0.72
            ib_y = 6.2 + (6.81 - 6.2) * u8
        else:
            ib_x = 13.4 - t * 0.72
            ib_y = 2.3 + min(t * 0.55, 9.5)
        iceberg.location = (ib_x, ib_y, 0.7 + math.sin(t * 1.2) * 0.10)
        iceberg.keyframe_insert("location", frame=f)

        # Compartment fill levels synced to beats
        l1 = clamp01((t - (t1s + 1.0)) / 3.8)
        l2 = clamp01((t - (t2s - 0.5)) / 3.6)
        l3 = clamp01((t - (t2s + 1.4)) / 3.6)
        l4 = clamp01((t - (t2s + 3.2)) / 3.8)
        l5 = clamp01((t - (t3s + 2.2)) / max(2.5, (t4s + 1.2) - (t3s + 2.2)))
        l6 = clamp01((t - (t4s + 1.4)) / max(3.5, (t5e - (t4s + 1.4))))
        levels = [l1, l2, l3, l4, l5, l6]

        for idx, lv in enumerate(levels):
            wobj, cap, max_h = comp_waters[idx]
            h = max(0.002, lv * max_h)
            wobj.scale = (1.0, 1.0, h)
            wobj.keyframe_insert("scale", frame=f)
            if lv > 0.02:
                cap.hide_render = False
                cap.hide_viewport = False
                cap.location.z = -2.08 + h
            else:
                cap.hide_render = True
                cap.hide_viewport = True
            cap.keyframe_insert("hide_render", frame=f)
            cap.keyframe_insert("location", index=2, frame=f)

        # Waterfall cascade & elongated splash droplets spilling from C5 -> C6
        spill = clamp01((t - (t4s + 0.5)) / 0.9)
        for wf in waterfall_objs:
            wf.hide_render = spill <= 0.02
            wf.hide_viewport = spill <= 0.02
            wf.scale = (1.0, 1.0, max(0.001, spill))
            wf.keyframe_insert("hide_render", frame=f)
            wf.keyframe_insert("scale", frame=f)
        for d, ph, dy in drops:
            if spill > 0.05:
                u = (ph + t * 1.45) % 1.0
                dx = -1.42 - u * 1.28
                dz = 1.15 + 0.12 * math.sin(u * math.pi * 0.5) - (u ** 2.0) * 3.12
                d.location = (dx, dy, dz)
                d.scale = (0.7 * spill, 0.7 * spill, 2.2 * spill)
            else:
                d.scale = (0.001, 0.001, 0.001)
            d.keyframe_insert("location", frame=f)
            d.keyframe_insert("scale", frame=f)

        # Ship pitch & sink
        stable_pitch = (l1 + l2 + l3 + l4) * math.radians(0.65)
        spill_pitch = ease_cubic(clamp01((t - (t4s + 1.0)) / max(4.0, t5e - (t4s + 1.0)))) * math.radians(21.5)
        total_pitch = stable_pitch + spill_pitch
        ship_pivot.rotation_euler = (0.0, total_pitch, 0.0)
        ship_pivot.location = (0.0, 0.0, -(stable_pitch * 2.2 + ease_cubic(clamp01((t - t5s) / max(3.0, t5e - t5s))) * 1.85))
        ship_pivot.keyframe_insert("rotation_euler", index=1, frame=f)
        ship_pivot.keyframe_insert("location", index=2, frame=f)

        # Forward cabin lights dim sequentially as bow plunges
        sink_u = clamp01((t - t5s) / max(2.5, t5e - t5s))
        for lx, wl in warm_lights:
            cutoff = (lx + 7.5) / 16.0
            wl.data.energy = 85.0 * clamp01(1.0 - max(0.0, sink_u * 1.4 - (1.0 - cutoff)))
            wl.data.keyframe_insert("energy", frame=f)

        # Gash visibility
        g_scale = 1.0 if t < t4e else max(0.001, 1.0 - (t - t4e) / 2.0)
        gash.scale = (8.9 * g_scale, 0.10, 0.16)
        gash.keyframe_insert("scale", frame=f)


def configure_render(scene, samples):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94

    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = samples
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.15


def main():
    args = parse_args()
    timing = json.loads(TIMING_PATH.read_text(encoding="utf-8"))

    clear_scene()
    scene = bpy.context.scene
    setup_world(scene)
    configure_render(scene, args.samples)

    mats = {
        "hull_red": make_mat("HullRed", (0.38, 0.045, 0.045), metallic=0.18, roughness=0.42, bump_scale=20.0, bump_strength=0.16),
        "hull_black": make_mat("HullBlack", (0.038, 0.048, 0.072), metallic=0.42, roughness=0.34, bump_scale=26.0, bump_strength=0.18),
        "gold_trim": make_mat("GoldTrim", (0.92, 0.70, 0.18), metallic=0.90, roughness=0.20, emission=(0.45, 0.30, 0.05), emission_strength=0.35),
        "steel_dark": make_mat("SteelDark", (0.055, 0.075, 0.11), metallic=0.58, roughness=0.42, bump_scale=16.0, bump_strength=0.14),
        "steel_rib": make_mat("SteelRib", (0.24, 0.30, 0.38), metallic=0.72, roughness=0.34),
        "deck_wood": make_mat("DeckWood", (0.40, 0.31, 0.21), metallic=0.05, roughness=0.60, bump_scale=30.0, bump_strength=0.12),
        "super_white": make_mat("SuperWhite", (0.72, 0.76, 0.82), metallic=0.04, roughness=0.38, coat=0.22),
        "cabin_wall": make_mat("CabinWall", (0.12, 0.15, 0.21), metallic=0.2, roughness=0.55),
        "window_warm": make_mat("WindowWarm", (1.0, 0.78, 0.35), emission=(1.0, 0.72, 0.25), emission_strength=2.9),
        "funnel_ochre": make_mat("FunnelOchre", (0.78, 0.44, 0.10), metallic=0.15, roughness=0.40, bump_scale=22.0, bump_strength=0.12),
        "funnel_black": make_mat("FunnelBlack", (0.025, 0.030, 0.042), metallic=0.30, roughness=0.44),
        "mast_wood": make_mat("MastWood", (0.52, 0.36, 0.14), roughness=0.55),
        "bronze": make_mat("Bronze", (0.86, 0.58, 0.20), metallic=0.94, roughness=0.22),
        "bulkhead_steel": make_mat("BulkheadSteel", (0.45, 0.54, 0.64), metallic=0.75, roughness=0.32, emission=(0.04, 0.08, 0.12), emission_strength=0.25),
        "bulkhead_crit": make_mat("BulkheadCrit", (0.82, 0.14, 0.14), metallic=0.55, roughness=0.28, emission=(0.95, 0.14, 0.10), emission_strength=1.25),
        "edeck_amber": make_mat("EDeckAmber", (0.98, 0.62, 0.08), metallic=0.4, roughness=0.22, emission=(1.0, 0.58, 0.04), emission_strength=2.8),
        "water_comp": make_comp_water_mat("WaterComp", critical=False),
        "water_crit": make_comp_water_mat("WaterCrit", critical=True),
        "water_foam": make_mat("WaterFoam", (0.75, 0.95, 1.0), roughness=0.22, emission=(0.55, 0.88, 1.0), emission_strength=1.9),
        "waterfall": make_waterfall_mat(),
        "gash_glow": make_mat("GashGlow", (1.0, 0.16, 0.08), emission=(1.0, 0.20, 0.06), emission_strength=4.2),
        "iceberg": make_iceberg_mat(),
        "ocean": make_ocean_mat(),
        "undersea": make_undersea_mat(),
        "waterline": make_mat("Waterline", (0.20, 0.78, 1.0), emission=(0.20, 0.78, 1.0), emission_strength=2.6),
        "vol_smoke": make_volumetric_smoke_mat(),
        "label_num": make_mat("LabelNum", (0.88, 0.96, 1.0), metallic=0.2, roughness=0.25, emission=(0.55, 0.82, 1.0), emission_strength=1.3),
        "label_crit": make_mat("LabelCrit", (1.0, 0.30, 0.28), metallic=0.2, roughness=0.25, emission=(1.0, 0.22, 0.18), emission_strength=2.1),
    }

    ship_pivot = bpy.data.objects.new("Titanic_Pivot", None)
    bpy.context.collection.objects.link(ship_pivot)

    build_lofted_hull(ship_pivot, mats)
    build_superstructure_and_details(ship_pivot, mats)
    comp_waters, waterfall_objs, drops, gash = build_bulkheads_and_water(ship_pivot, mats)
    iceberg = build_iceberg(mats)
    build_ocean(mats)
    warm_lights = setup_lights(ship_pivot)

    cam_target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(cam_target)
    cam_target.location = (1.8, 0.3, 0.5)

    bpy.ops.object.camera_add(location=(15.2, -35.0, 6.0))
    cam = bpy.context.active_object
    cam.name = "HeroCamera"
    cam.data.lens = 38.0
    cam.data.clip_end = 350.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = cam_target
    cam.data.dof.aperture_fstop = 3.2
    track = cam.constraints.new("TRACK_TO")
    track.target = cam_target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    scene.camera = cam

    animate_scene(
        scene, timing, ship_pivot, iceberg, comp_waters, waterfall_objs, drops, gash,
        warm_lights, cam, cam_target,
    )

    blend_path = HERE / "titanic_cutaway.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    if args.stills:
        stills_dir = HERE / "stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        frames = [int(x.strip()) for x in args.stills.split(",") if x.strip()]
        for fr in frames:
            fr_clamped = max(1, min(timing["total_frames"], fr))
            scene.frame_set(fr_clamped)
            scene.render.filepath = str(stills_dir / f"blender-f{fr_clamped:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(json.dumps({"mode": "stills", "count": len(frames), "elapsedSec": round(dt, 2), "secPerFrame": round(dt / len(frames), 3)}))

    if args.render_anim:
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        if args.frame_range:
            s_fr, e_fr = [int(x.strip()) for x in args.frame_range.split(",")]
            scene.frame_start = max(1, s_fr)
            scene.frame_end = min(timing["total_frames"], e_fr)
        scene.render.filepath = str(out_dir / "f_")
        t0 = time.time()
        bpy.ops.render.render(animation=True)
        dt = time.time() - t0
        n_rend = scene.frame_end - scene.frame_start + 1
        print(json.dumps({
            "mode": "anim",
            "range": [scene.frame_start, scene.frame_end],
            "frames": n_rend,
            "elapsedSec": round(dt, 2),
            "secPerFrame": round(dt / n_rend, 3),
            "outDir": str(out_dir),
        }))


if __name__ == "__main__":
    main()
