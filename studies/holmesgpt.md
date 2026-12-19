# HolmesGPT — многоисточниковый RCA-агент для incident investigation

[Структурированная запись и связи](../catalog/studies/holmesgpt.md)

## Источник

- Repository: https://github.com/HolmesGPT/holmesgpt
- Документация: https://holmesgpt.dev/
- Обнаружено: 2026-12-18
- Лицензия: Apache-2.0
- Статус проекта: CNCF Sandbox

## Возможности

HolmesGPT использует agentic loop для расследования инцидентов через Prometheus, Grafana, Loki, Kubernetes, Docker, SQL databases, Elasticsearch/OpenSearch, облачные API, Jira и другие toolsets. Есть memory-safe execution, server-side filtering, streaming больших результатов, operator mode и интеграции с alerting systems.

## Доказательность

- Интеграции и read-only investigation path — VERIFIED from repository and documentation.
- Write/remediation paths также существуют для отдельных toolsets, поэтому утверждение read-only относится только к базовой конфигурации.
- RCA accuracy на AKUZ — UNKNOWN.
- Causal correctness и устойчивость к prompt injection — NEEDS_EVIDENCE.
- Production autonomous remediation — NOT_APPROVED.

## Project fit

Наиболее сильное соответствие — AKUZ incident RCA: PostgreSQL, DNS/GSS, Prometheus/Grafana, application logs, session storms, WAL и replication queues. Вторичное соответствие — DSH и UltraReview как research object.

## Решение

**19 декабря 2026 г. Пилот AKUZ закрыт. HolmesGPT не внедрять.** Предварительная рекомендация P1 для AKUZ снята. Выигрыш на синтетических задачах не подтверждает преимущество оркестрации в рабочей среде.

[Итоги и ограничения](../reviews/holmesgpt/2026-12-19-akuz-closure.md) · [Что заимствовать для AKUZ](../portfolio/2026-12-19/holmesgpt-akuz.md)
