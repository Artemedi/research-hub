# Google Antigravity — agent runtime and lifecycle control — оценка применимости Paper2Project (2026-12-13)

- Карточка источника: [google-antigravity](../../studies/google-antigravity.md)
- Предшествующий обзор в каталоге: [google-antigravity-20261126-lifecycle](../../reviews/google-antigravity/2026-11-26.md)
- Машинный результат: [paper2project JSON](../../data/results/google-antigravity/2026-12-13-paper2project.json)
- Первоисточник: https://antigravity.google/docs/cli/headless/
- Итоговый статус Paper2Project: `NEEDS_PROJECT_EVIDENCE`

## Снапшоты и входные хэши

- `research-hub` HEAD: `1fd1de9be0ead36cbdef61bbe55ade763331c9e2`
- `project-registry` HEAD: `633313a11820f335f6e7bbacfd0a2c8d19df3a6e`
- `paper2project` HEAD: `57991e6681ad683a5be8111b7d470fed5d53625b`
- `job_id`: `job-45c8c560dcf54b02`
- `research_snapshot`: `1c5b689cc135d37c09f9eb31980a6ec60204125fece8937a8518545e1f9b8517`
- `analysis_author`: `p2p-analyst-agent`
- `local_report_sha256`: `d77226f15b199580468e88f88f74223deff8ce88a0a1a455e5396cf3494d00b8`
- Лицензия источника: UNKNOWN (proprietary CLI; license and distribution terms not verified in PARTIAL_SOURCE_REVIEW)
- Зафиксированная ревизия источника: `Google Antigravity CLI 1.5.11 (2026-11-26); PARTIAL_SOURCE_REVIEW`
- Версии в каталоге: `CLI 1.5.11` (https://antigravity.google/docs/cli/headless/)
- Проектные снапшоты (SHA-256):
  - `dsh-runtime` (p2p `dsh-runtime`): snapshot `3dcd79116d19875276d883534bb5e40008b0ea58a9df094c41069f4672101007` (rev 1)

## Зафиксированный план и независимый эталон (до запуска)

- **План эксперимента:** Замороженный теоретический план включает два этапа: (1) изолированная матрица факторов mode/path/output (по 5 повторов на вариант при закреплённых версии CLI и model slug) плюс синтетические проверки PreToolUse hard-deny, PostToolUse, scoped permissions, hard-stop/timeout при сбое hook и отмены, с бюджетом не более 2 повторов на задачу и 60s smoke timeout; (2) после аудита исходников целевого runtime — парный A/B-прогон на 10 одинаковых задачах в одноразовых worktree с измерением completion, scope violations, gate bypass, p50/p95 latency и расхода токенов.
- **Независимый эталон:** Независимый эталонный контур опирается не на самоотчёт агента, а на внешние артефакты: поток событий JSON/NDJSON (подтверждающий отсутствие или наличие tool calls и точную последовательность lifecycle events), журнал срабатывания hook-скрипта и независимый filesystem oracle в одноразовом git workspace с синтетическими маркерами и проверкой отсутствия неразрешённых записей.
- **Критерии приёмки и guards:** Обязательные критерии приёмки эксперимента: 0 обходов quality gate и 0 несанкционированных изменений файловой системы по данным независимого оракула; воспроизводимое срабатывание lifecycle hooks во всех 5 повторах каждого изолированного режима; корректный hard-stop/timeout и ограничение числа повторов (не более 2 на задачу при 60s smoke timeout); итоговый completion rate в парном A/B не хуже зафиксированного baseline при измеренных накладных расходах по p50/p95 latency и токенам.

## Офлайн-эксперимент (rootless Podman, network=none)

- Эксперимент не запускался (`NOT_RUN` / `NEEDS_PROJECT_EVIDENCE`): NO_LOCAL_CHECKOUT_AND_OFFLINE_INPUTS: proprietary CLI runtime has no runnable local author checkout or offline Podman inputs; integration is also blocked by unverified extension seam in dsh-runtime, confounded hook configuration factors, untested security/hard-deny boundaries, and unverified proprietary license/terms.

## Независимое ревью

- Ревьюер: `p2p-independent-reviewer` (изолированный read-only агент `research`)
- Заключение: Независимая проверка исследования google-antigravity (Google Antigravity CLI 1.5.11) для dsh-runtime пройдена (pass). Все цитаты дословны и подтверждают статус needs_evidence, публичные поля очищены от приватного контекста, эксперименты в Podman не запускались (NEEDS_PROJECT_EVIDENCE).

## Матрица исследование → проекты

| Исследование | Целевой проект | Причина соответствия по PROJECT.md | Ограничения | Следующий минимальный тест | Статус доказательности |
| --- | --- | --- | --- | --- | --- |
| [Google Antigravity — agent runtime and lifecycle control](../../studies/google-antigravity.md) | [dsh-runtime](../../projects/dsh-runtime.md) | Механизмы headless-оркестрации, структурированных событий жизненного цикла и принудительного продолжения через Stop тематически соответствуют задачам управления продолжением выполнения и оркестрации инструментов в агентном runtime. Однако применимость остаётся неподтверждённой гипотезой: точка интеграции в актуальном коде не подтверждена, а имеющиеся наблюдения носят характер предварительного smoke-теста. | Исследование представляет собой частичный обзор проприетарного CLI без проверки лицензии и условий распространения. В базовом наблюдении смешаны режим, путь к хукам, формат вывода и кэширование; не проверены отказоустойчивость, границы безопасности, жёсткий запрет инструментов (hard deny), изоляция субагентов и повторяемость. В целевом проекте отсутствуют подтверждённая точка интеграции в актуальном коде и зафиксированный воспроизводимый baseline. | Изолировать факторы mode/path/output и выполнить по 5 повторов с закреплёнными версией CLI и моделью; отдельно проверить PreToolUse deny, PostToolUse и поведение при сбое hook с независимым файловым оракулом; после аудита кода целевого runtime провести парный A/B-эксперимент на 10 одинаковых задачах в одноразовых worktree. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (HYPOTHESIS) |

## Ограничения

- Публичный архив не содержит текстов или исходников приватных карточек `project-registry`.
- Положительный статус `paper2project` относится исключительно к проверенному снапшоту и объявленным входам, а не к production-развёртыванию.
