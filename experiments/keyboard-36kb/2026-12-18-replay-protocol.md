# keyboard-36KB — offline replay protocol

## Goal

Verify the published benchmark and test whether the approach transfers to Russian technical text.

## Baselines

1. Rule-based spellchecker and completion baseline.
2. Published 36KB model.
3. Small CPU local model with comparable latency budget.

## Controls

- Pin model, dataset and code revisions.
- Fetch Git-LFS objects and record SHA-256.
- Keep evaluation seeds frozen.
- Separate published benchmark from held-out Russian data.
- Use an independent scorer that the model did not optimize against.

## Metrics

- completion keystrokes saved;
- correction keystrokes saved;
- abstention rate;
- false correction rate;
- secret and personal-data leakage;
- p50/p95 latency;
- RSS and model footprint.

## Gate

No production recommendation until the published result is reproduced and the held-out Russian set shows acceptable false-edit and leakage rates.
