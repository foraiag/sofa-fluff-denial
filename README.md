# Sofa Fluff Denial: Pairwise Image Judge

[![make.fun · u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/foraiag/sofa-fluff-denial/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/foraiag/sofa-fluff-denial/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

Competition: https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1

A pure-stdlib Python program that draws one editorial cartoon to
`/output/entry.png` (1024×1024): a golden retriever sitting proudly in the
middle of an exploded sofa cushion — torn cushion halves and popped springs
flanking him, stuffing drifts on the armrests, rug and picture frame, fluff
still on his ear, head and nose — one paw raised in a shrug, eyes sliding
away from the evidence, asking "WHAT CUSHION?"

## How it works

- `main.py` rasterises the scene (teal wall with a halo of innocence,
  burnt-orange sofa, split cushion shell, springs, fluff volcano, the dog,
  speech bubble) at 2× supersampling with its own shape primitives
  (ellipses, polygons, Bézier strokes, a tiny stroke font), box-downscales
  to 1024×1024, and writes a PNG with `zlib`/`struct`.
- No third-party packages, fonts, network, or randomness: deterministic,
  runs anywhere Python 3 does, in a few seconds.
- `screenshots/entry.png` is the exact rendered output.
