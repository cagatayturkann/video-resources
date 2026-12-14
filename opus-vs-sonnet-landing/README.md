# Opus vs Sonnet: same landing page, same prompt

One prompt ([`PROMPT.md`](PROMPT.md)), sent to Claude Code 5 times with Opus 5.5 and 5 times with Sonnet 5.5
(Claude Code 2.1.331, `claude -p --model <opus|sonnet> --output-format json`, an empty folder each run, 15 Dec 2026).
Cost is the `total_cost_usd` the CLI reports (API list price, not a subscription bill); time is `duration_ms`.

**See all 10 pages side by side:** https://cagatayturkann.github.io/video-resources/opus-vs-sonnet-landing/

| Model | Run | Model id | Cost | Time | Page |
|---|---|---|---|---|---|
| Opus | 1 | `claude-opus-5-5` | $0.83 | 79 s | [open](opus/run-1/index.html) |
| Opus | 2 | `claude-opus-5-5` | $0.85 | 88 s | [open](opus/run-2/index.html) |
| Opus | 3 | `claude-opus-5-5` | $0.82 | 83 s | [open](opus/run-3/index.html) |
| Opus | 4 | `claude-opus-5-5` | $0.81 | 80 s | [open](opus/run-4/index.html) |
| Opus | 5 | `claude-opus-5-5` | $0.80 | 75 s | [open](opus/run-5/index.html) |
| Sonnet | 1 | `claude-sonnet-5-5` | $0.36 | 51 s | [open](sonnet/run-1/index.html) |
| Sonnet | 2 | `claude-sonnet-5-5` | $0.34 | 42 s | [open](sonnet/run-2/index.html) |
| Sonnet | 3 | `claude-sonnet-5-5` | $0.35 | 47 s | [open](sonnet/run-3/index.html) |
| Sonnet | 4 | `claude-sonnet-5-5` | $0.37 | 52 s | [open](sonnet/run-4/index.html) |
| Sonnet | 5 | `claude-sonnet-5-5` | $0.36 | 50 s | [open](sonnet/run-5/index.html) |

- Average: Opus $0.82 and 81 s, Sonnet $0.35 and 48 s (2.3x the cost).
- In every run Opus cost more than twice as much and took at least 22 s longer.
- All 10 pages have the hero, the waitlist form, the CSS phone with 4 products and 3 feature cards. The form behaviour was not tested.

Each page is the model's output as written, one `index.html`, no edits.
