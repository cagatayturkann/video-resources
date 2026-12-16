# One prompt, one Three.js jellyfish

One prompt ([`PROMPT.md`](PROMPT.md)), sent to Claude Code 3 times with Opus (`claude -p --model opus --output-format json`,
an empty folder each run, 15 Dec 2026). Each run wrote one `index.html` that loads Three.js from a CDN. No follow-up prompt,
no edits to the files. Cost is the `total_cost_usd` the CLI reports (API list price, not a subscription bill).

**Watch the jellyfish from the video live:** https://cagatayturkann.github.io/video-resources/threejs-jellyfish/

| Run | Lines | Cost | Turns | File |
|---|---|---|---|---|
| 1 | 498 | $1.40 | 10 | [open](run-1/index.html) · [live](https://cagatayturkann.github.io/video-resources/threejs-jellyfish/run-1/) |
| 2 (in the video) | 549 | $1.75 | 8 | [open](index.html) · [live](https://cagatayturkann.github.io/video-resources/threejs-jellyfish/) |
| 3 | 559 | $1.89 | 11 | [open](run-3/index.html) · [live](https://cagatayturkann.github.io/video-resources/threejs-jellyfish/run-3/) |

- All 3 ran first try with no console errors.
- In all 3 the bell glows brighter than intended (overexposed); the files are shown as the model wrote them.
- The runs went in parallel, so their times are not compared.
- Needs a browser with WebGL and an internet connection (Three.js 0.170.0 comes from jsDelivr).
