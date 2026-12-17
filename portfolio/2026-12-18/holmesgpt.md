# Portfolio fit — HolmesGPT

| Исследование | Целевой проект | Причина | Ограничения | Следующий тест | Статус |
|---|---|---|---|---|---|
| HolmesGPT | AKUZ incident RCA | Многоисточниковая корреляция PostgreSQL, DNS/GSS, Prometheus/Grafana и application logs | causal correctness и data isolation не подтверждены | replay на 3–5 frozen AKUZ incidents | SHORTLIST / P1 |
| HolmesGPT | DSH Runtime | agentic loop, tool orchestration and evidence collection | прямой integration seam не подтверждён | read-only tool selection replay | HYPOTHESIS |
| HolmesGPT | UltraReview | хороший объект для проверки RCA evidence, prompt injection и causal claims | требует независимого oracle | adversarial incident bundle audit | QUALIFIED FOR RESEARCH |
| HolmesGPT | CircumVolve | прямого соответствия нет | network bypass не решает | не проводить | NO_FIT |

## Decision

Начать controlled AKUZ pilot. Production credentials и write-capable integrations не использовать.
