# Graphify on FastAPI: does it cut Claude Code tokens?

Posts about [Graphify](https://github.com/Graphify-Labs/graphify) say it cuts Claude Code tokens up to 70x. I tested it on
one real question in the [FastAPI](https://github.com/fastapi/fastapi) repo (15 Dec 2026): 5 runs without Graphify,
5 runs with it, same prompt, same model (Sonnet), same flags.

**Result: no reduction on this question.** Average tokens per answer were 107K without Graphify and 144K with it.
That +35% is an average of 5 runs per side, and the plain runs alone spread from 69K to 151K, so it is within noise.
Don't read it as "Graphify always costs more". The firm part is that it did not save tokens here.

All 10 answers were correct (all 6 key functions and files named). In all 5 Graphify runs, Claude queried the graph first,
then still opened `fastapi/dependencies/utils.py` and `fastapi/routing.py` itself.

## Where "628x" comes from

`graphify benchmark` printed "628x fewer tokens per query" for this same graph. It compares one graph query (~1,392 tokens)
with reading the whole codebase (~874K tokens). In my 10 runs Claude Code never read the whole codebase; it searched and read the parts it
needed, so that number doesn't describe these sessions.

## Files

| File | What it does |
|---|---|
| [`prompt.txt`](prompt.txt) | The question sent in every run |
| [`setup.sh`](setup.sh) | Makes two clones of FastAPI at the tested commit, installs Graphify 0.9.105 and builds the graph in one of them (no AI calls, free) |
| [`run.sh`](run.sh) | Runs the prompt 5 times on each side with `claude -p`, alternating, then prints the table (about $1 in API credits) |
| [`measure.py`](measure.py) | Reads the JSON results and prints tokens, cost, time and an answer check per run |
| [`results.md`](results.md) | My 10 runs (plus 1 run of `--strict` mode) |

Tokens = input + cache creation + cache read + output, the whole context each run used.

## Run it on your own code

```sh
./setup.sh work     # FastAPI clones + Graphify graph
./run.sh work       # 10 runs, then the table
```

To test your own repo, put it in place of the two clones (`work/plain/fastapi`, `work/graph/fastapi`), run the three
`graphify` lines from `setup.sh` in the graph copy, and write a question you really ask into `prompt.txt`.
`--setting-sources project,local` and `--strict-mcp-config` keep your global settings, hooks and MCP servers out of both sides.

## Limits

- One repo, one narrow question, one model, 5 runs per side. Graphify may do better on big, multi-session work.
- The graph was code-only (`--code-only`, built in 12 s for $0). The full `/graphify .` also runs Claude over docs and
  images; that cost is not included here.
- Needs Claude Code (`claude` on PATH), git and Python 3.
