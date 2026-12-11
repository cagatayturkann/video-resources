#!/usr/bin/env python3
"""What your Claude Code usage would cost at API list prices, and how much of it is Turkish.

Reads the session logs Claude Code keeps on your own computer (~/.claude/projects/**/*.jsonl).
Nothing is sent anywhere: no network calls, no API key. Python 3.9+, standard library only.

Total: from the real `usage` of every assistant API call (input, cache writes 5 min / 1 h,
cache reads, output), counted once per message id.

Turkish share (estimate): Turkish prose in your messages and in Claude's text answers is
turned into tokens with a measured ratio (0.50 Claude tokens per Turkish character, 20 real
prompts). Every call re-reads the Turkish collected so far from the cache, writes new Turkish
to the cache once, and the Turkish Claude writes is output. English equivalent = Turkish / 1.94.

Usage:
  python3 bill.py                       # last 30 days, USD
  python3 bill.py --days 7 --usdtry 51.1  # also in TL at the rate you give
  python3 bill.py --exclude work --exclude client-x   # skip project folders containing these words
  python3 bill.py --json result.json    # also save the full result
"""
import argparse
import glob
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path.home() / ".claude" / "projects"
TR_TOKENS_PER_CHAR = 0.5003  # 805 Claude tokens / 1,609 characters, 20 Turkish prompts
TR_EN_RATIO = 1.94           # same 20 prompts: 805 Turkish / 415 English tokens

# $/MTok: input, output, cache read. Cache write = input x1.25 (5 min) / x2 (1 h).
# Update these if the price list changes.
PRICES = {
    "claude-opus-5-5": (4.0, 20.0, 0.20),
    "claude-sonnet-5-5": (2.0, 10.0, 0.10),
    "claude-fable-5-2": (8.0, 40.0, 0.20),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),  # cache read assumed 0.1x input
}
HAIKU_LONG = (0.50, 2.50, 0.05)  # Haiku 5.5 prompts over 100K tokens
FAST_MULT = {"claude-opus-5-5": 2.0, "claude-fable-5-2": 2.0}

TR_LETTERS = set("çğıöşüÇĞİÖŞÜ")
TR_STOP = set("""ve bir bu için ile da de ne mi mı mu mü çok ama gibi daha olarak şu var yok ben
sen biz siz nasıl neden şimdi sonra önce kadar değil ya hem her hiç yani bunu şunu onu bana
sana böyle şöyle evet hayır tamam olsun olur yap bak bi diye ki""".split())
EN_STOP = set("""the a an to of and is in it for on with this that be are i you we let me will from as at
by not or have has can if then now do does was were my your our its so but all just should would""".split())
TR_SUFFIX = re.compile(r"(lar|ler|lari|leri|yor|mış|miş|muş|dı|di|du|dü|tı|ti|tu|nın|nin|nun|sını|sini|ını|ini|dan|den|tan|ten|daki|deki|ıyla|iyle|ması|mesi|acak|ecek)$")
WORD = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüâîû]+")
FENCE = re.compile(r"```.*?```", re.S)
TAGGED = re.compile(r"<([a-zA-Z][\w-]*)(?:\s[^>]*)?>.*?</\1>", re.S)


def turkish_chars(text):
    """Characters of Turkish prose in a text block (code fences removed); 0 if not Turkish."""
    prose = FENCE.sub("", text)
    words = WORD.findall(prose)
    if len(words) < 2:
        return 0
    tr = en = 0
    for w in words:
        lw = w.lower()
        if lw in EN_STOP:
            en += 1
        elif (set(w) & TR_LETTERS) or lw in TR_STOP or TR_SUFFIX.search(lw):
            tr += 1
    return len(prose.strip()) if tr / len(words) >= 0.3 and tr > 2 * en else 0


def user_texts(msg):
    c = msg.get("content")
    if isinstance(c, str):
        items = [c]
    elif isinstance(c, list):
        items = [b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"]
    else:
        items = []
    out = []
    for t in items:
        t = TAGGED.sub("", t)  # system reminders, command output, hook events
        if not t.startswith("Caveat:"):
            out.append(t)
    return out


def call_cost(model, speed, u):
    pin, pout, pread = PRICES[model]
    prompt = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
    if model == "claude-haiku-5-5" and prompt > 100_000:
        pin, pout, pread = HAIKU_LONG
    mult = FAST_MULT.get(model, 1.0) if speed == "fast" else 1.0
    cc = u.get("cache_creation") or {}
    w1h = cc.get("ephemeral_1h_input_tokens")
    w5m = cc.get("ephemeral_5m_input_tokens")
    if w1h is None and w5m is None:
        w5m, w1h = u.get("cache_creation_input_tokens") or 0, 0
    parts = {
        "input": (u.get("input_tokens") or 0) * pin,
        "cache_write": (w5m or 0) * pin * 1.25 + (w1h or 0) * pin * 2.0,
        "cache_read": (u.get("cache_read_input_tokens") or 0) * pread,
        "output": (u.get("output_tokens") or 0) * pout,
    }
    return {k: v * mult / 1e6 for k, v in parts.items()}, (pin, pread, mult, 2.0 if (w1h or 0) else 1.25), prompt


def scan(days, exclude):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    since_iso = since.strftime("%Y-%m-%dT%H:%M:%S")
    files = [f for f in glob.glob(str(ROOT / "**" / "*.jsonl"), recursive=True)
             if not any(x.lower() in f.lower() for x in exclude) and os.path.getmtime(f) >= since.timestamp()]
    files.sort(key=os.path.getmtime)

    seen = set()
    tot, tr, tr_tok = defaultdict(float), defaultdict(float), defaultdict(float)
    by_model = defaultdict(lambda: defaultdict(float))
    sub = defaultdict(float)
    unknown = defaultdict(int)
    n_calls = n_sessions = 0

    for f in files:
        is_sub = "/subagents/" in f.replace(os.sep, "/")
        ctx = pending = 0.0   # Turkish tokens in context / added since the last call
        calls, order = {}, []
        has_call = False
        try:
            fh = open(f, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"assistant"' not in line and '"user"' not in line and "compact_boundary" not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                t = r.get("type")
                if t == "system" and r.get("subtype") == "compact_boundary":
                    ctx = pending = 0.0
                    continue
                if t == "user":
                    if r.get("isMeta"):
                        continue
                    for txt in user_texts(r.get("message") or {}):
                        c = turkish_chars(txt) * TR_TOKENS_PER_CHAR
                        ctx += c
                        pending += c
                    continue
                if t != "assistant":
                    continue
                m = r.get("message") or {}
                mid = m.get("id") or r.get("uuid")
                if mid not in calls:
                    calls[mid] = {"model": m.get("model"), "usage": m.get("usage") or {},
                                  "speed": (m.get("usage") or {}).get("speed"), "ts": r.get("timestamp") or "",
                                  "tr_read": ctx - pending, "tr_write": pending, "tr_out": 0.0}
                    order.append(mid)
                    pending = 0.0
                elif m.get("usage"):
                    calls[mid]["usage"] = m["usage"]
                for b in m.get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "text":
                        c = turkish_chars(b.get("text", "")) * TR_TOKENS_PER_CHAR
                        calls[mid]["tr_out"] += c
                        ctx += c
                        pending += c

        for mid in order:
            c = calls[mid]
            if mid in seen or c["ts"] < since_iso:
                seen.add(mid)
                continue
            seen.add(mid)
            model = c["model"]
            if model not in PRICES:
                unknown[model] += 1
                continue
            parts, (pin, pread, mult, wmul), prompt = call_cost(model, c["speed"], c["usage"])
            tr_in = c["tr_read"] + c["tr_write"]
            if tr_in > prompt and tr_in > 0:  # never more Turkish than the call actually sent
                s = prompt / tr_in
                c["tr_read"] *= s
                c["tr_write"] *= s
            tr_out = min(c["tr_out"], c["usage"].get("output_tokens") or 0)
            tr["cache_read"] += c["tr_read"] * pread * mult / 1e6
            tr["cache_write"] += c["tr_write"] * pin * wmul * mult / 1e6
            tr["output"] += tr_out * PRICES[model][1] * mult / 1e6
            tr_tok["read"] += c["tr_read"]
            tr_tok["write"] += c["tr_write"]
            tr_tok["output"] += tr_out
            cost = sum(parts.values())
            for k, v in parts.items():
                tot[k] += v
            by_model[model]["usd"] += cost
            by_model[model]["calls"] += 1
            sub["subagent" if is_sub else "main"] += cost
            n_calls += 1
            has_call = True
        if has_call and not is_sub:
            n_sessions += 1

    total = sum(tot.values())
    tr_total = sum(tr.values())
    saving = tr_total * (1 - 1 / TR_EN_RATIO)
    return {
        "window_days": days, "since_utc": since_iso, "files_read": len(files),
        "sessions": n_sessions, "api_calls": n_calls, "excluded": exclude,
        "unknown_models_skipped": dict(unknown),
        "bill_usd": {k: round(v, 2) for k, v in tot.items()} | {"total": round(total, 2)},
        "by_model_usd": {k: round(v["usd"], 2) for k, v in by_model.items()},
        "main_vs_subagents_usd": {k: round(v, 2) for k, v in sub.items()},
        "turkish_usd": {k: round(v, 2) for k, v in tr.items()} | {"total": round(tr_total, 2)},
        "turkish_tokens": {k: round(v) for k, v in tr_tok.items()},
        "turkish_share_pct": round(100 * tr_total / total, 2) if total else 0,
        "saving_if_english_usd": round(saving, 2),
        "saving_pct_of_bill": round(100 * saving / total, 2) if total else 0,
    }


def num(x, d=2):
    """Turkish number format: 1.234,56"""
    return f"{x:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def main():
    ap = argparse.ArgumentParser(description="Claude Code API-equivalent bill and Turkish share")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--usdtry", type=float, help="USD/TRY rate to also show TL (no rate is fetched)")
    ap.add_argument("--exclude", action="append", default=[], help="skip project folders whose path contains this")
    ap.add_argument("--json", help="also save the full result to this file")
    a = ap.parse_args()
    if not ROOT.is_dir():
        sys.exit(f"Claude Code kayıtları bulunamadı: {ROOT}")

    r = scan(a.days, a.exclude)
    b = r["bill_usd"]
    tl = (lambda x: f"  ({num(x * a.usdtry, 0)} TL)") if a.usdtry else (lambda x: "")
    pct = (lambda x: f"%{num(100 * x / b['total'], 1)}") if b["total"] else (lambda x: "-")
    print(f"\nSon {a.days} gün · {r['sessions']} oturum · {r['api_calls']} çağrı (API fiyat listesi karşılığı)\n")
    print(f"{'Kalem':<22}{'USD':>12}{'Pay':>8}")
    for k, name in (("cache_read", "Önbellekten okuma"), ("cache_write", "Önbelleğe yazma"),
                    ("output", "Cevaplar (çıktı)"), ("input", "Önbelleksiz girdi")):
        print(f"{name:<22}{num(b.get(k, 0)):>12}{pct(b.get(k, 0)):>8}{tl(b.get(k, 0))}")
    print(f"{'TOPLAM':<22}{num(b['total']):>12}{'':>8}{tl(b['total'])}\n")
    for m, usd in sorted(r["by_model_usd"].items(), key=lambda x: -x[1]):
        print(f"  {m:<20}{num(usd):>12}{pct(usd):>8}")
    print(f"\nTürkçe kısım (tahmin): {num(r['turkish_usd']['total'])} USD, faturanın %{num(r['turkish_share_pct'], 1)}{tl(r['turkish_usd']['total'])}")
    print(f"Hepsi İngilizce olsaydı en fazla: {num(r['saving_if_english_usd'])} USD daha az, faturanın %{num(r['saving_pct_of_bill'], 1)}{tl(r['saving_if_english_usd'])}")
    if r["unknown_models_skipped"]:
        print(f"Fiyatı bilinmeyen modeller atlandı: {r['unknown_models_skipped']}")
    print("\nAbonelik kullanıyorsan bu ödediğin para değil, aynı kullanımın API fiyatı.")
    if a.json:
        Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=2))
        print(f"Ayrıntı: {a.json}")


if __name__ == "__main__":
    main()
