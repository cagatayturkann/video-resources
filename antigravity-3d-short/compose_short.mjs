// Composite Blender 1080x1920 frames + Glass Kit HUD + synced kinetic Turkish captions + mixed audio -> final MP4.
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = resolve(fileURLToPath(import.meta.url), "..");
const FRAMES_DIR = resolve(process.argv[2] || "/tmp/ag-blender-titanic/frames");
const OUT_MP4 = resolve(HERE, "titanic-3d-short-final.mp4");
const STILLS_DIR = resolve(HERE, "final-stills");
const AUDIO_WAV = resolve(HERE, "short-mix.wav");
const TIMING = JSON.parse(readFileSync(resolve(HERE, "short-timing.json"), "utf-8"));
const TOTAL = TIMING.total_frames;
const FPS = TIMING.fps;
const W = 1080;
const H = 1920;

mkdirSync(STILLS_DIR, { recursive: true });
const stillSet = new Set([20, 260, 480, 650, 860].map((f) => Math.min(f, TOTAL)));

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".png": "image/png",
  ".json": "application/json",
};

const server = createServer((req, res) => {
  const clean = (req.url || "/").split("?")[0];
  let full;
  if (clean.startsWith("/frames/")) {
    full = resolve(FRAMES_DIR, clean.slice("/frames/".length));
  } else {
    full = resolve(HERE, clean === "/" ? "hud-compositor.html" : clean.slice(1));
  }
  try {
    const data = readFileSync(full);
    res.writeHead(200, { "Content-Type": MIME[extname(full)] || "application/octet-stream" });
    res.end(data);
  } catch {
    res.writeHead(404);
    res.end("Not found");
  }
});

await new Promise((r) => server.listen(0, "127.0.0.1", r));
const httpPort = server.address().port;

// Any Chrome / Chromium works. Set CHROME_PATH, or the default macOS Google Chrome path is used.
const CHROME = process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const cdpPort = 9400 + Math.floor(Math.random() * 400);
const profile = "/tmp/ag-blender-titanic/.chrome-hud";
rmSync(profile, { recursive: true, force: true });

const chrome = spawn(CHROME, [
  "--headless=new",
  "--no-sandbox",
  "--disable-dev-shm-usage",
  `--remote-debugging-port=${cdpPort}`,
  `--user-data-dir=${profile}`,
  `--window-size=${W},${H}`,
  "--hide-scrollbars",
  "--autoplay-policy=no-user-gesture-required",
  "about:blank",
], { stdio: "ignore" });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let target;
for (let i = 0; i < 60 && !target; i++) {
  try {
    const list = await (await fetch(`http://127.0.0.1:${cdpPort}/json`)).json();
    target = list.find((t) => t.type === "page");
  } catch {
    await sleep(200);
  }
}
if (!target) {
  chrome.kill();
  server.close();
  throw new Error("Chrome CDP did not start");
}

const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r, { once: true }));
let seq = 0;
const pending = new Map();
ws.addEventListener("message", (m) => {
  const d = JSON.parse(m.data);
  if (d.id && pending.has(d.id)) {
    const { res, rej } = pending.get(d.id);
    pending.delete(d.id);
    d.error ? rej(new Error(d.error.message)) : res(d.result);
  }
});
const send = (method, params = {}) =>
  new Promise((res, rej) => {
    const i = ++seq;
    pending.set(i, { res, rej });
    ws.send(JSON.stringify({ id: i, method, params }));
  });

await send("Page.enable");
await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: `http://127.0.0.1:${httpPort}/hud-compositor.html` });
await sleep(700);
await send("Runtime.evaluate", { expression: `window.__initTiming(${JSON.stringify(TIMING)})` });

const t0 = Date.now();
const ff = spawn("ffmpeg", [
  "-loglevel", "error", "-y",
  "-f", "image2pipe", "-framerate", String(FPS), "-i", "-",
  "-i", AUDIO_WAV,
  "-map", "0:v:0", "-map", "1:a:0",
  "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium",
  "-c:a", "aac", "-b:a", "192k", "-shortest",
  OUT_MP4,
], { stdio: ["pipe", "inherit", "inherit"] });

for (let f = 1; f <= TOTAL; f++) {
  const fname = `f_${String(f).padStart(4, "0")}.jpg`;
  await send("Runtime.evaluate", {
    expression: `window.__renderFrame(${f}, "http://127.0.0.1:${httpPort}/frames/${fname}")`,
    awaitPromise: true,
  });
  const { data } = await send("Page.captureScreenshot", { format: "jpeg", quality: 94 });
  const buf = Buffer.from(data, "base64");
  ff.stdin.write(buf);
  if (stillSet.has(f)) {
    writeFileSync(join(STILLS_DIR, `final-f${String(f).padStart(4, "0")}.jpg`), buf);
  }
  if (f % 150 === 0 || f === TOTAL) {
    process.stdout.write(`[compose] frame ${f}/${TOTAL}\n`);
  }
}

ff.stdin.end();
await new Promise((r) => ff.on("close", r));

const elapsedSec = ((Date.now() - t0) / 1000).toFixed(2);
const bytes = statSync(OUT_MP4).size;
ws.close();
chrome.kill();
server.close();
await new Promise((r) => chrome.on("exit", r));
try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch {}

console.log(JSON.stringify({
  out: OUT_MP4,
  frames: TOTAL,
  fps: FPS,
  duration: TIMING.duration,
  elapsedSec: Number(elapsedSec),
  bytes,
  mb: Number((bytes / (1024 * 1024)).toFixed(2)),
}));
