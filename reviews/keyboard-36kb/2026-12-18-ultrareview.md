# UltraReview — makes-sense/keyboard 36KB

## Verdict

**QUALIFIED FOR RESEARCH / PROTOTYPING**

## Evidence

Полный writeup доступен в Hugging Face Space. Публичны модель, evaluation dataset, training dataset и исходный код `makes_sense` в форке Halo. Автор сообщает пять frozen evaluation sets, три первоначальных seed и четыре дополнительных training seed. Все пять запусков, по заявлению автора, превзошли macOS по completion и correction.

Заявленные результаты deployed run:

| Job | Set | macOS | Keyboard |
|---|---|---:|---:|
| Complete | chat | +0.039 | +0.243 |
| Complete | commit messages | -0.494 | +0.145 |
| Fix | chat | +1.9 | +7.0 |
| Fix | commit messages | -8.0 | +7.0 |
| Fix | real typos | -5.5 | +3.9 |

These are author-reported benchmark results. They are not independent acceptance evidence.

## Risks

- The model is specialized, not a general local LLM.
- The 4KB guard is materially weaker than the teacher.
- The writeup documents personal-data completion failures.
- Russian-language quality is untested.
- Browser demo timing is not hardware timing.
- Reproducibility requires fetching Git-LFS objects and validating hashes.
- Mixed-source dataset licensing needs review before redistribution.

## Project fit

| Target | Fit | Status |
|---|---:|---|
| DSH Runtime | Medium | HYPOTHESIS |
| UltraReview | Medium | QUALIFIED FOR RESEARCH |
| Bazzite local AI tooling | High | HYPOTHESIS |
| AKUZ | Low | NO_FIT |
| CircumVolve / TСПУ | None | NO_FIT |
| Trading agent | Low | NO_FIT |

## Minimum experiment

Re-run the published evaluation from a clean checkout, then add a held-out Russian benchmark. Compare the tiny model with a rule-based baseline and a small CPU model. Measure p50/p95 latency, RAM, correction error, abstention rate and secret-leak rate.

## Acceptance gate

Advance only if published results are reproduced within a pre-registered tolerance, no critical secret leakage appears on held-out data, and Russian correction beats the rule baseline without unacceptable false edits. This record does not authorize production integration.
