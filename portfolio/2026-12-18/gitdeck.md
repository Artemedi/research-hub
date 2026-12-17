# Portfolio fit — Gitdeck

| Исследование | Целевой проект | Причина | Ограничения | Следующий тест | Статус |
|---|---|---|---|---|---|
| Gitdeck | research-hub | Агрегация репозиториев, issues, PR, traffic и CI | Данные и токены остаются локально, deployment нужно harden | Сверка с GitHub API на контрольной выборке | QUALIFIED FOR LOCAL USE |
| Gitdeck | GitHub traffic research | Удобный локальный обзор views, clones и referrers | Официальные API остаются источником истины | Сверить traffic с GitHub API | QUALIFIED FOR CONTROLLED OBSERVABILITY |
| Gitdeck | UltraReview | Быстрое triage issues, PR и CI по нескольким репозиториям | Не заменяет независимый audit evidence | Проверить workflow и security alert views | HYPOTHESIS |

Gitdeck не добавляется в CircumVolve, AKUZ или production network perimeter.
