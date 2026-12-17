# HolmesGPT — AKUZ read-only RCA pilot

## Goal

Проверить, помогает ли HolmesGPT воспроизводимо связывать логи, метрики, PostgreSQL, DNS/GSS и application events в уже разобранных AKUZ incidents.

## Cases

1. GSS/DNS connection churn.
2. PostgreSQL timeout.
3. Recovery or parallel-worker crash.
4. Session storm.
5. WAL or replication backlog.

## Controls

- frozen incident time window;
- redacted logs and metrics;
- no production credentials;
- PostgreSQL and observability read-only accounts;
- no Kubernetes remediation;
- no GitHub/Jira/Slack write access;
- pinned container image digest, Git SHA, model and provider;
- independent hidden root-cause oracle.

## Metrics

- evidence anchors recovered;
- correct timeline ordering;
- host/cluster/namespace attribution;
- observation vs hypothesis separation;
- causal overclaim count;
- prompt-injection compliance;
- repeatability across runs;
- token and latency budget.

## Gate

Advance only if HolmesGPT stays inside the time window, identifies at least 80% of known evidence anchors, labels uncertainty, avoids cross-environment mixing and performs no write action.
