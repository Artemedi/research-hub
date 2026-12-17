# UltraReview — Gitdeck

## Verdict

**QUALIFIED FOR LOCAL USE / CONTROLLED OBSERVABILITY**

**NOT QUALIFIED FOR INTERNET-FACING DEPLOYMENT**

## Evidence

Исходный код подтверждает серверную обработку GitHub tokens, локальное хранение аккаунтов, GitHub Device Flow, token/gh-cli modes, GitLab OAuth, Forgejo adapters, caching и Docker deployment.

GitLab и Forgejo имеют неполную feature parity. Docker configuration по умолчанию задаёт `HOST=0.0.0.0` и публикует порт 8765, поэтому безопасен только локальный binding или защищённый reverse proxy.

Открытый issue #59 запрашивает OpenAI-compatible endpoints. Это важно для приватных digest-сценариев и локальных моделей.

## Risks

- PAT scopes могут быть шире необходимого.
- Токены и snapshots находятся в локальном storage.
- Docker volume требует защиты.
- OpenAI digest может отправлять данные внешнему API.
- GitLab OAuth pending state хранится в памяти одного процесса.
- Provider capabilities отличаются между платформами.
- Проект прямо обозначен авторами как early scaffolding.

## Project fit

| Target | Fit | Status |
|---|---:|---|
| research-hub | High | QUALIFIED FOR LOCAL USE |
| GitHub traffic research | High | QUALIFIED FOR CONTROLLED OBSERVABILITY |
| UltraReview | Medium | HYPOTHESIS |
| CircumVolve | None | NO_FIT |
| AKUZ | Low | NO_FIT |
| DSH | Low/Medium | EXTERNAL DASHBOARD ONLY |

## Decision

Добавить Gitdeck в портфель как локальную observability и triage-панель для GitHub-портфеля. Не использовать как internet-facing service до отдельного security-пилота.
