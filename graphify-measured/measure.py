#!/usr/bin/env python3
"""Recompute the trial table from plain-N.json / graph-N.json (and graphstrict-1.json)."""
import json, os, statistics as st
H = os.path.dirname(os.path.abspath(__file__))
KEYS = ["solve_dependencies", "dependencies/utils.py", "get_request_handler", "routing.py",
        "get_dependant", "run_endpoint_function"]

def load(side, n):
    p = os.path.join(H, f"{side}-{n}.json")
    if not os.path.exists(p): return None
    d = json.load(open(p)); u = d["usage"]
    inp, cc, cr, out = (u["input_tokens"], u["cache_creation_input_tokens"],
                        u["cache_read_input_tokens"], u["output_tokens"])
    hit = [k for k in KEYS if k in d["result"]]
    return dict(run=f"{side}-{n}", cost=d["total_cost_usd"], ms=d["duration_ms"], turns=d["num_turns"],
                input=inp, cache_create=cc, cache_read=cr, output=out,
                total_a=inp + cc + cr + out, uncached_b=inp + out, keys=len(hit),
                answer="correct" if len(hit) == len(KEYS) else "partly")

rows = {s: [r for n in range(1, 6) if (r := load(s, n))] for s in ("plain", "graph")}
strict = load("graphstrict", 1)
M = ["cost", "ms", "turns", "total_a", "uncached_b", "output", "cache_read", "cache_create"]

def table(rs):
    print("| run | cost USD | ms | turns | input | cache_create | cache_read | output | (a) total incl cache+out | (b) uncached in+out | answer keys |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rs:
        print(f"| {r['run']} | {r['cost']:.4f} | {r['ms']} | {r['turns']} | {r['input']} | {r['cache_create']} | "
              f"{r['cache_read']} | {r['output']} | {r['total_a']} | {r['uncached_b']} | {r['keys']}/{len(KEYS)} {r['answer']} |")

table(rows["plain"] + rows["graph"] + ([strict] if strict else []))
summary = {}
print("\n| metric | plain avg | graph avg | plain/graph | plain min-max | graph min-max | graph<plain in all 5 pairs | graph<plain in all 25 cross pairs |")
print("|---|---|---|---|---|---|---|---|")
for m in M:
    p = [r[m] for r in rows["plain"]]; g = [r[m] for r in rows["graph"]]
    pa, ga = st.mean(p), st.mean(g)
    pair = all(b < a for a, b in zip(p, g)); cross = max(g) < min(p)
    summary[m] = dict(plain_avg=pa, graph_avg=ga, ratio_plain_over_graph=pa / ga, plain_min=min(p), plain_max=max(p),
                      graph_min=min(g), graph_max=max(g), graph_lower_in_all_pairs=pair, graph_lower_than_every_plain=cross)
    print(f"| {m} | {pa:.4f} | {ga:.4f} | {pa/ga:.2f} | {min(p)}-{max(p)} | {min(g)}-{max(g)} | {pair} | {cross} |")
summary["answers"] = {s: [r["answer"] for r in rows[s]] for s in rows}
if strict: summary["graph_strict_run"] = strict
json.dump(summary, open(os.path.join(H, "summary.json"), "w"), indent=1)
