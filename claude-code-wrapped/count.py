#!/usr/bin/env python3
"""Claude Code Wrapped: count your own Claude Code numbers from the logs on your machine.

Reads ~/.claude/projects/**/*.jsonl (Claude Code's local session logs) and prints sessions, messages you typed,
questions, your most-used words, night share, commands Claude Code ran, and tokens. Standard-library Python 3.9+,
no network, no API key: nothing leaves your computer.

  python3 count.py                          # everything in your logs
  python3 count.py --days 75                # the last 75 days
  python3 count.py --since 2026-10-01 --until 2026-12-14
  python3 count.py --words ok,thanks,why    # also count messages containing these words
  python3 count.py --json wrapped.json      # write every number to a file too

How it counts (so the numbers are honest):
- "Your message" = a user turn Claude Code marked as typed by a human (turnOrigin "human"); older logs without that mark
  fall back to plain-text user turns. Messages copied into resumed or forked sessions are counted once (by uuid).
- One model reply is written to the log as several lines that repeat the same token usage, so tokens and commands are
  counted once per reply id / tool call id. Subagents are included in tokens and commands, not in your messages.
- Times are your computer's local time.
"""
import argparse
import glob
import json
import os
import re
from collections import Counter
from datetime import datetime, timedelta

ROOT = os.path.expanduser("~/.claude/projects")
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.UNICODE)
TAGGED = re.compile(r"<([a-z-]+)>.*?</\1>", re.S)
# Small Turkish + English stop list so the top words are words you chose, not grammar.
STOP = set("""
a an and are as at be but by can do does for from have how i if in is it its me my no not of on or so that the this to
was we what when where which who why will with you your just also then there they them than too very would should
could all any one more some can't don't it's i'm
bir bu şu ve de da ki mi mı mu mü ile için ama ben sen o biz siz onlar ne nasıl neden çok daha gibi var yok olarak
bi olan bunu şunu ona buna şuna ya hem en her şey sonra önce kadar diye ise eğer çünkü yani bana sana beni seni onu
""".split())


def text_of(msg):
    c = msg.get("content")
    if isinstance(c, str):
        parts = [c]
    elif isinstance(c, list):
        parts = [b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"]
    else:
        parts = []
    return TAGGED.sub("", " ".join(parts)).strip()


def local(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
    except (ValueError, AttributeError):
        return None


def scan(since, until):
    files = glob.glob(os.path.join(ROOT, "**", "*.jsonl"), recursive=True)
    human, plain = {}, {}          # uuid -> (session, time, text)
    marked = False                 # do these logs carry turnOrigin at all?
    usage, bash = {}, set()        # reply id -> usage ; Bash tool-call ids
    tools = Counter()
    for f in files:
        is_sub = "/subagents/" in f.replace(os.sep, "/")
        try:
            fh = open(f, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"user"' not in line and '"assistant"' not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                t = local(r.get("timestamp") or "")
                if t is None or (since and t < since) or (until and t >= until):
                    continue
                kind = r.get("type")
                if kind == "user" and not is_sub and not r.get("isMeta") and not r.get("isSidechain"):
                    origin = r.get("turnOrigin")
                    marked = marked or origin is not None
                    msg = r.get("message") or {}
                    txt = text_of(msg)
                    key = r.get("uuid") or f"{f}:{r.get('timestamp')}"
                    row = (r.get("sessionId") or f, t, txt)
                    if origin == "human":
                        human[key] = row
                    elif origin is None and isinstance(msg.get("content"), str) and txt and not msg["content"].startswith("<"):
                        plain[key] = row
                elif kind == "assistant":
                    m = r.get("message") or {}
                    rid = m.get("id") or r.get("uuid")
                    if m.get("usage"):
                        usage[rid] = m["usage"]  # the last line of a reply carries its final usage
                    for b in m.get("content") or []:
                        if isinstance(b, dict) and b.get("type") == "tool_use":
                            tid = b.get("id") or f"{rid}:{b.get('name')}"
                            if tid not in bash:
                                tools[b.get("name") or "?"] += 1
                                bash.add(tid)
    msgs = list(human.values()) if marked else list(plain.values())
    if marked:  # logs from before the mark existed still count, as plain text
        old = {k: v for k, v in plain.items() if k not in human}
        msgs += list(old.values())
    return msgs, usage, tools


def main():
    ap = argparse.ArgumentParser(description="Claude Code Wrapped: your numbers from local Claude Code logs")
    ap.add_argument("--days", type=int, help="only the last N days")
    ap.add_argument("--since", help="start date YYYY-MM-DD (local time, inclusive)")
    ap.add_argument("--until", help="end date YYYY-MM-DD (local time, exclusive)")
    ap.add_argument("--words", help="comma-separated words: count messages containing each")
    ap.add_argument("--top", type=int, default=5, help="how many top words to show (default 5)")
    ap.add_argument("--json", help="also write every number to this file")
    a = ap.parse_args()

    since = datetime.fromisoformat(a.since) if a.since else None
    until = datetime.fromisoformat(a.until) if a.until else None
    if a.days:
        since = (until or datetime.now()) - timedelta(days=a.days)
    if not os.path.isdir(ROOT):
        raise SystemExit(f"No Claude Code logs found at {ROOT}")

    msgs, usage, tools = scan(since, until)
    if not msgs:
        raise SystemExit("No messages found in that window.")
    days = {t.date() for _, t, _ in msgs}
    hours = [0] * 24
    for _, t, _ in msgs:
        hours[t.hour] += 1
    words = Counter()
    for _, _, txt in msgs:
        words.update({w for w in (m.group(0).lower() for m in WORD.finditer(txt)) if len(w) >= 2 and w not in STOP})
    asked = {}
    for w in (a.words.split(",") if a.words else []):
        w = w.strip().lower()
        pat = re.compile(r"(?<!\w)" + re.escape(w) + r"(?!\w)")
        asked[w] = sum(1 for _, _, txt in msgs if pat.search(txt.lower()))
    tok = Counter()
    for u in usage.values():
        tok["input"] += u.get("input_tokens") or 0
        tok["cache_read"] += u.get("cache_read_input_tokens") or 0
        tok["cache_write"] += u.get("cache_creation_input_tokens") or 0
        tok["output"] += u.get("output_tokens") or 0
    total = sum(tok.values())
    first, last = min(t for _, t, _ in msgs), max(t for _, t, _ in msgs)
    n = len(msgs)
    night = sum(hours[0:5])
    out = {
        "window": [(since or first).strftime("%Y-%m-%d"), (until - timedelta(days=1) if until else last).strftime("%Y-%m-%d")],
        "active_days": len(days),
        "sessions": len({s for s, _, _ in msgs}),
        "messages": n,
        "questions": sum(1 for _, _, txt in msgs if "?" in txt),
        "night_00_05_share": round(100 * night / n, 1),
        "busiest_hour": max(range(24), key=lambda h: hours[h]),
        "hours": hours,
        "top_words": words.most_common(a.top),
        "words": asked,
        "commands_bash": tools.get("Bash", 0),
        "top_tools": tools.most_common(5),
        "replies": len(usage),
        "tokens": dict(tok, total=total),
    }

    g = lambda x: f"{x:,}"
    print(f"\n  CLAUDE CODE WRAPPED   {out['window'][0]} → {out['window'][1]}  ({len(days)} active days)\n")
    print(f"  Sessions          {g(out['sessions'])}")
    print(f"  Messages you typed {g(n)}")
    print(f"  Questions (with ?) {g(out['questions'])}  ({round(100 * out['questions'] / n)}%)")
    print(f"  Night 00:00–05:00  {out['night_00_05_share']}% of your messages")
    print(f"  Busiest hour       {out['busiest_hour']:02d}:00  ({g(hours[out['busiest_hour']])} messages)")
    print("  Your top words     " + ", ".join(f"{w} ({g(c)})" for w, c in out["top_words"]))
    for w, c in asked.items():
        print(f"  Messages with \"{w}\"  {g(c)}")
    print(f"  Commands run (Bash) {g(out['commands_bash'])}")
    print(f"  Tokens             {total / 1e9:,.2f} billion  ({tok['cache_read'] / 1e9:,.2f} billion read from cache)\n")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
