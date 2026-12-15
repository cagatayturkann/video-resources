"""How often was each Claude Code skill you installed actually used?

Reads your local Claude Code logs (~/.claude/projects/**/*.jsonl) and the skills installed in ~/.claude/skills
(plus <project>/.claude/skills with --project). A skill counts as opened when:
  - Claude called the Skill tool with it,
  - a /<skill> command record exists (you typed it, or an agent loaded it from its `skills:` line),
  - Claude read its SKILL.md file,
  - Claude ran a script from the skill's folder (a Bash command with .../skills/<name>/...).
For every skill it also says whether it is linked: named in a CLAUDE.md / AGENTS.md rule file or in an agent file
(~/.claude/agents/*.md). No network, no API key, standard-library Python 3.9+.

  python3 count.py                      # all your history
  python3 count.py --days 30            # last 30 days
  python3 count.py --since 2026-10-01 --until 2026-12-14
  python3 count.py --project ~/code/app # also that project's .claude/skills
  python3 count.py --json skills.json   # write the numbers to a file too
"""
import argparse, collections, datetime as dt, glob, json, os, re

ap = argparse.ArgumentParser()
ap.add_argument("--days", type=int)
ap.add_argument("--since")
ap.add_argument("--until")
ap.add_argument("--project", action="append", default=[])
ap.add_argument("--json")
a = ap.parse_args()

HOME = os.path.expanduser("~")
since = a.since or ((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=a.days)).strftime("%Y-%m-%d") if a.days else "")
until = a.until or "9999"

dirs = [os.path.join(HOME, ".claude/skills")] + [os.path.join(os.path.expanduser(p), ".claude/skills") for p in a.project]
installed = {}
for d in dirs:
    if os.path.isdir(d):
        for n in sorted(os.listdir(d)):
            if os.path.isfile(os.path.join(d, n, "SKILL.md")):
                installed.setdefault(n, d)
if not installed:
    raise SystemExit("No skills found in " + ", ".join(dirs))

# rule files and agent files that can link a skill
link_files = [os.path.join(HOME, ".claude", f) for f in ("CLAUDE.md", "AGENTS.md")]
link_files += glob.glob(os.path.join(HOME, ".claude/agents/*.md"))
for p in a.project:
    root = os.path.expanduser(p)
    link_files += [os.path.join(root, f) for f in ("CLAUDE.md", "AGENTS.md")] + glob.glob(os.path.join(root, ".claude/agents/*.md"))
texts = {}
for f in link_files:
    try:
        texts[f] = open(f, errors="ignore").read()
    except OSError:
        pass

def skills_lines(text):
    """Names listed under an agent's `skills:` key (inline `skills: a, b` / `[a, b]` or a `- a` block)."""
    out, block = set(), False
    for line in text.splitlines():
        m = re.match(r"\s*skills:\s*(.*)$", line)
        if m:
            out |= {s.strip(" '\"") for s in m.group(1).strip("[] ").split(",") if s.strip(" '\"")}
            block = not m.group(1).strip()
        elif block and re.match(r"\s*-\s+", line):
            out.add(line.split("-", 1)[1].strip(" '\""))
        elif block and line.strip():
            block = False
    return out


def linked(name):
    """Files that really link the skill: the agent's `skills:` line, or a line that names it as `name` or /name
    together with the word "skill" (e.g. "run the `security-check` skill"). A plain word or a mention of the
    command elsewhere does not count (the word "pipeline" does not link a skill called pipeline).
    The line after the name is read too, since rule files wrap long sentences."""
    n = re.escape(name)
    pat = re.compile(r"(?<![\w/-])/" + n + r"(?![\w-])|`/?" + n + r"`")
    hits = [os.path.basename(f) for f, t in texts.items()
            if name in skills_lines(t) or any(pat.search(l) and re.search(r"(?i)\bskills?\b", l + " " + nxt)
                                              for l, nxt in zip(t.splitlines(), t.splitlines()[1:] + [""]))]
    return ", ".join(sorted(set(hits)))


tool, cmd, reads, ran = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
seen_tool, seen_uuid = set(), set()
cmd_re = re.compile(r"<command-name>/?([\w:.-]+)</command-name>")
read_re = re.compile(r"/skills/([\w.-]+)/SKILL\.md$")
INTERP = {"bash", "sh", "zsh", "python", "python3", "node", "npx", "tsx", "uv", "run", "-I", "-u"}
script_re = re.compile(r"skills/([\w.-]+)/\S*\.(?:sh|py|mjs|cjs|js|ts)$")


def runs(command):
    """Skills whose script a command executes: the script is the first word of a command segment, or follows an interpreter."""
    out = set()
    for seg in re.split(r"&&|\|\||[;|\n()]", command):
        words = [w.strip("'\"") for w in seg.split() if "=" not in w or w.startswith("/")]
        while words and words[0] in INTERP:
            m = script_re.search(words[1]) if len(words) > 1 else None
            if m:
                out.add(m.group(1))
                break
            words = words[1:]
        if words:
            m = script_re.search(words[0])
            if m:
                out.add(m.group(1))
    return out
first = last = None
for path in glob.glob(os.path.join(HOME, ".claude/projects/**/*.jsonl"), recursive=True):
    try:
        fh = open(path, errors="ignore")
    except OSError:
        continue
    with fh:
        for line in fh:
            if '"Skill"' not in line and "command-name" not in line and "skills/" not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            ts = d.get("timestamp") or ""
            if not ts or ts < since or ts >= until:
                continue
            first = ts if first is None or ts < first else first
            last = ts if last is None or ts > last else last
            c = (d.get("message") or {}).get("content")
            if d.get("type") == "assistant" and isinstance(c, list):
                for b in c:
                    if not isinstance(b, dict) or b.get("type") != "tool_use" or b.get("id") in seen_tool:
                        continue
                    inp = b.get("input") or {}
                    if b.get("name") == "Skill":
                        seen_tool.add(b["id"]); tool[str(inp.get("skill", "")).split(":")[-1]] += 1
                    elif b.get("name") == "Read":
                        r = read_re.search(str(inp.get("file_path", "")))
                        if r:
                            seen_tool.add(b["id"]); reads[r.group(1)] += 1
                    elif b.get("name") == "Bash":
                        hit = {n for n in runs(str(inp.get("command", ""))) if n in installed}
                        if hit:
                            seen_tool.add(b["id"])
                            for n in hit:
                                ran[n] += 1
            elif d.get("type") == "user" and d.get("uuid") not in seen_uuid:
                text = c if isinstance(c, str) else " ".join(b.get("text", "") for b in (c or []) if isinstance(b, dict))
                names = cmd_re.findall(text)
                if names:
                    seen_uuid.add(d.get("uuid"))
                for n in names:
                    cmd[n.split(":")[-1]] += 1

rows = sorted(({"skill": n, "opened": tool[n] + cmd[n] + reads[n] + ran[n], "skill_tool": tool[n], "command": cmd[n],
                "read": reads[n], "ran": ran[n], "linked_in": linked(n)} for n in installed), key=lambda r: (-r["opened"], r["skill"]))
used = [r for r in rows if r["opened"]]
never = [r for r in rows if not r["opened"]]
w = max(len(r["skill"]) for r in rows)
print(f"installed {len(rows)} · opened {len(used)} · never opened {len(never)}")
print(f"logs {(first or '-')[:10]} → {(last or '-')[:10]}\n")
print(f"{'skill'.ljust(w)}  opened  tool  cmd  read  ran  linked in")
for r in rows:
    print(f"{r['skill'].ljust(w)}  {r['opened']:6}  {r['skill_tool']:4}  {r['command']:3}  {r['read']:4}  {r['ran']:3}  {r['linked_in'] or '-'}")
unlinked = [r["skill"] for r in never if not r["linked_in"]]
if never:
    print(f"\nnever opened and not named in any rule or agent file: {len(unlinked)} of {len(never)}")
if a.json:
    json.dump({"since": since or None, "until": a.until, "first": first, "last": last, "rows": rows}, open(a.json, "w"), indent=1)
