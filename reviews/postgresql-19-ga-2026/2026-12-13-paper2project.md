# PostgreSQL 19 GA — 2026-11-19 — оценка применимости Paper2Project (2026-12-13)

- Карточка источника: [postgresql-19-ga-2026](../../studies/postgresql-19-ga-2026.md)
- Предшествующий обзор в каталоге: [postgresql-19-ga-2026-release-notes](../../portfolio/2026-11-23/review.md)
- Машинный результат: [paper2project JSON](../../data/results/postgresql-19-ga-2026/2026-12-13-paper2project.json)
- Первоисточник: https://www.postgresql.org/docs/19/release-19.html
- Итоговый статус Paper2Project: `ANALYSIS_ONLY`

## Снапшоты и входные хэши

- `research-hub` HEAD: `1fd1de9be0ead36cbdef61bbe55ade763331c9e2`
- `project-registry` HEAD: `633313a11820f335f6e7bbacfd0a2c8d19df3a6e`
- `paper2project` HEAD: `57991e6681ad683a5be8111b7d470fed5d53625b`
- `job_id`: `job-9154e1deba004fd9`
- `research_snapshot`: `0ba0c8fd2879f23088b49c737d78433af9e06ed1234f496734fde99b6f44aeb8`
- `analysis_author`: `p2p-analyst-agent`
- `local_report_sha256`: `b1faaab02a88831c14f6a34957b8e08d1e75827d10932e08af7fb11c28a4ca5e`
- Лицензия источника: PostgreSQL License (official PostgreSQL 19 release notes)
- Зафиксированная ревизия источника: `PostgreSQL 19 GA (2026-11-19), HTML SHA-256 0a80486df4b6714d349b15188496bc10751228ee7c478a8c802a9e88d09c86e6`
- Версии в каталоге: `19.0` (https://www.postgresql.org/docs/19/release-19.html)
- Проектные снапшоты (SHA-256):
  - `Wiki_PG` (p2p `wiki-pg`): snapshot `4d7f245b9d194842fd171da320a9f910d231ecc57e222b923737b9146d6b9e1d` (rev 1)
  - `developer-safe-dotnet-core` (p2p `developer-safe-dotnet-core`): snapshot `c725cd0be6a891ad551e35b51cac3e4f5149d37281fb6e3e871f762d9f87ccaf` (rev 1)

## Зафиксированный план и независимый эталон (до запуска)

- **План эксперимента:** Замороженный теоретический план: (1) для Wiki_PG — запустить два изолированных контейнера PostgreSQL 18 и PostgreSQL 19 без сети, снять официальные `pg_settings` и статистику, прогнать штатный коллектор и read-only MCP на одинаковых запросах для проверки версионного разделения настроек I/O workers и отсутствия регрессий парсинга; (2) для developer-safe-dotnet-core — заблокировано до получения исходного кода, после чего планируется сравнение PG18 и PG19 на конкурентном сценарии get-or-create (50 потоков) с контролем корректности и задержек.
- **Независимый эталон:** Независимым эталоном (oracle) выступает прямой SQL-запрос к системным представлениям `pg_settings` и `pg_stat_*` (плюс `current_setting('server_version_num')`) на тех же изолированных экземплярах PG18 и PG19, а для конкурентного get-or-create — проверка инвариантов уникальности и итогового состояния строк напрямую в таблице PostgreSQL и `pg_locks`.
- **Критерии приёмки и guards:** Для Wiki_PG: 100% совпадение значений GUC, числовой версии сервера и порта между независимым SQL-эталоном (`pg_settings` / `server_version_num`) на живых серверах PG18 и PG19, штатным коллектором и read-only MCP при сохранении `status=no_snapshot` для отсутствующих снимков и отсутствии ошибок парсинга новых параметров I/O workers. Для developer-safe-dotnet-core: сначала получение доступа к исходному коду, фиксация commit SHA и воспроизводимого baseline; затем на изолированном стенде PG18 vs PG19 100% совпадение итогового состояния строк и уникальности при 50 параллельных get-or-create, без регрессии p95 и ожиданий блокировок.

## Офлайн-эксперимент (rootless Podman, network=none)

- Эксперимент не запускался (`NOT_RUN` / `ANALYSIS_ONLY`): NO_LOCAL_AUTHOR_CHECKOUT: local_author_checkout is empty; no runnable checkout or offline inputs exist for Podman on disk.

## Независимое ревью

- Ревьюер: `p2p-independent-reviewer` (изолированный read-only агент `research`)
- Заключение: Независимая проверка исследования postgresql-19-ga-2026 завершена: оба проекта (wiki-pg и developer-safe-dotnet-core) получили review_decision=pass. Все цитаты дословны и соответствуют контексту, ограничения и отсутствие локального checkout отражены честно, граница public/private соблюдена. Эксперименты в Podman не выполнялись (experiment_receipts пуст), поэтому для обоих проектов установлен статус NEEDS_PROJECT_EVIDENCE (verify_experiment=false), а add_backlink=true выставлен только для подтверждённого кандидата wiki-pg.

## Матрица исследование → проекты

| Исследование | Целевой проект | Причина соответствия по PROJECT.md | Ограничения | Следующий минимальный тест | Статус доказательности |
| --- | --- | --- | --- | --- | --- |
| [PostgreSQL 19 GA — 2026-11-19](../../studies/postgresql-19-ga-2026.md) | [Wiki_PG](../../projects/Wiki_PG.md) | Релиз PostgreSQL 19 GA напрямую затрагивает диагностику настроек I/O (замена `io_workers` на четыре новых параметра) и диагностические представления. Парсер и хранилище Wiki_PG уже подтвердили на синтетических снимках сохранение версии сервера, порта и значений параметров, что делает проект подходящим кандидатом для валидации на живых снимках PG18 и PG19. | Синтетическая проверка охватила только пять GUC и локальную SQLite на одном окружении без реальных серверов PG18/PG19, сквозного запуска штатного коллектора, read-only MCP на данных PG19 и без проверки REPACK CONCURRENTLY, autovacuum scoring или репликации. Локальный checkout для запуска в Podman отсутствует. | Сравнить вывод официального `pg_settings` на двух одноразовых контейнерах PG18 и PG19 с выводом штатного коллектора и read-only MCP без изменения продакшена. | DEFERRED / PAPER2PROJECT_ANALYSIS_ONLY (VERIFIED) |
| [PostgreSQL 19 GA — 2026-11-19](../../studies/postgresql-19-ga-2026.md) | [developer-safe-dotnet-core](../../projects/developer-safe-dotnet-core.md) | Согласно авторскому описанию, проект использует ручной PostgreSQL SQL без ORM, проверку дрейфа схемы и HiLo-идентификаторы, поэтому новая конструкция `ON CONFLICT DO SELECT` и изменения оптимизатора в PostgreSQL 19 потенциально релевантны. Однако без доступа к исходному коду и baseline применимость остаётся неподтверждённой гипотезой. | Отсутствуют URL репозитория, исходный код, зафиксированный commit SHA, воспроизводимый baseline и подтверждение поддержки PostgreSQL 19. Все выводы основаны только на авторском описании без возможности локального запуска. | После получения доступа к исходникам и фиксации baseline выполнить сравнительный прогон PG18 против PG19 на 50 параллельных операциях get-or-create с проверкой уникальности, p95 и ожиданий блокировок. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (AUTHOR_STATED) |

## Ограничения

- Публичный архив не содержит текстов или исходников приватных карточек `project-registry`.
- Положительный статус `paper2project` относится исключительно к проверенному снапшоту и объявленным входам, а не к production-развёртыванию.
