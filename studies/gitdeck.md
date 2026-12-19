# Gitdeck — локальная observability и triage-панель для GitHub-портфеля

[Структурированная запись и связи](../catalog/studies/gitdeck.md)

## Источник

- Repository: https://github.com/debba/gitdeck
- Обнаружено: 2026-12-18
- Версия на момент обзора: 1.0.11

## Возможности

Локальная Node/React-панель для GitHub, GitLab и Forgejo-compatible платформ. GitHub поддерживает репозитории, issues, pull requests, traffic, CI, security alerts, daily digest и health signals. Токены обрабатываются backend и сохраняются локально в `~/.gitdeck`.

## Доказательность

- GitHub backend, account store, OAuth и provider adapters — VERIFIED from source.
- GitLab/Forgejo feature parity — LIMITED. Их capability matrix не включает traffic, CI workflows, projects, code search и dependents.
- Local token handling — VERIFIED, security of deployment configuration — NEEDS_EVIDENCE.
- Production readiness — NOT_ESTABLISHED.

## Решение

**Gitdeck — локальная observability и triage-панель для GitHub-портфеля.**

Подходящее применение — Bazzite или другой локальный хост, контроль репозиториев, traffic, issues, PR и CI. Не публиковать напрямую в интернет без отдельного security hardening.
