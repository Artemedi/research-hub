# Portfolio review — keyboard-36KB

## Shortlist

| Исследование | Целевой проект | Причина | Ограничения | Следующий тест | Статус доказательности |
|---|---|---|---|---|---|
| makes-sense/keyboard 36KB | DSH Runtime | tiny local model, deterministic edge inference, abstention and local guard are relevant architectural patterns | no verified DSH integration seam, English-only evidence | isolated CPU replay and held-out Russian benchmark | HYPOTHESIS |
| makes-sense/keyboard 36KB | UltraReview | useful subject for claims-vs-artifacts, benchmark leakage and reproducibility audit | author results are not independent acceptance | clean-checkout replay with hashes and independent oracle | QUALIFIED FOR RESEARCH |
| makes-sense/keyboard 36KB | Bazzite local AI tooling | can test local inference without cloud and with low resource budgets | hardware target is microcontroller, not desktop | compare tiny model, rules and CPU baseline | HYPOTHESIS |

## Decision

Keep as a research candidate for tiny local models and privacy-preserving edge inference. Do not integrate into production, AKUZ, CircumVolve or the TСПУ workstream.

## Priority

P2. Run the offline replay before any implementation work.
