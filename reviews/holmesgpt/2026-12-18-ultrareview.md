# UltraReview — HolmesGPT

## Verdict

**QUALIFIED FOR CONTROLLED RCA RESEARCH**

**HIGH POTENTIAL FOR AKUZ INCIDENT INVESTIGATION**

**NOT APPROVED FOR AUTONOMOUS REMEDIATION**

## Confirmed

Репозиторий содержит CLI/API agentic loop и toolsets для Prometheus, Grafana, Loki, Kubernetes, Docker, SQL databases, Elasticsearch/OpenSearch, GitHub, GitLab, alerting systems and cloud providers. Проект Apache-2.0 и CNCF Sandbox.

Важная граница: README заявляет read-only access, но отдельные integrations поддерживают Kubernetes remediation и GitHub PR creation. Поэтому write-capable paths должны считаться отдельным режимом повышенного риска.

## AKUZ fit

HolmesGPT может коррелировать PostgreSQL timeout, DNS/GSS latency, Npgsql churn, session storms, WAL/replication backlog, application logs and infrastructure metrics. Это соответствует текущему AKUZ incident workstream.

## Risks

- prompt injection через логи, annotations, issue text and external documents;
- широкие credentials в Docker Compose, включая kubeconfig, AWS and GCP config;
- внешний LLM provider видит переданные incident data;
- Docker image не закреплён digest;
- убедительные causal overclaims при неполном временном окне;
- перепутанный host, cluster, namespace or environment;
- write/remediation actions при избыточных credentials.

## Decision

P1 pilot for AKUZ, read-only only. Autonomous remediation, GitHub writes, Kubernetes changes and production write-back are prohibited until separate security and evidence gates pass.
