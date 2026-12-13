# StateComp — State-Conditioned Context Compression — оценка применимости Paper2Project (2026-12-13)

- Карточка источника: [statecomp](../../studies/statecomp.md)
- Предшествующий обзор в каталоге: [fulltext-statecomp-2026-11-05](../../reviews/statecomp/2026-11-05-full-text.md)
- Машинный результат: [paper2project JSON](../../data/results/statecomp/2026-12-13-paper2project.json)
- Первоисточник: https://arxiv.org/abs/2609.27298
- Итоговый статус Paper2Project: `NEEDS_PROJECT_EVIDENCE`

## Снапшоты и входные хэши

- `research-hub` HEAD: `1fd1de9be0ead36cbdef61bbe55ade763331c9e2`
- `project-registry` HEAD: `633313a11820f335f6e7bbacfd0a2c8d19df3a6e`
- `paper2project` HEAD: `57991e6681ad683a5be8111b7d470fed5d53625b`
- `job_id`: `job-e778dbbf199245db`
- `research_snapshot`: `62ca5c6d299f7b5c4cda6814d4498f33b97defba4c78ee89d44c0ed6a91bb6f4`
- `analysis_author`: `p2p-analyst-agent`
- `local_report_sha256`: `ec130df5009ba2abe26100dd9bc404c2b03cf88738b02a2278c2b055f82f224e`
- Лицензия источника: UNKNOWN (arXiv:2609.27298v1 paper only; no author code checkout)
- Зафиксированная ревизия источника: `arXiv:2609.27298v1 (HTML SHA-256: 7caead064c722dbb4859b6e5077e37f780c27fc7da32cac524d45d2742dfb1c6)`
- Версии в каталоге: `The card identifies the work but does not pin the reviewed version.` (https://arxiv.org/abs/2609.27298), `arxiv:v1` (https://arxiv.org/html/2609.27298v1)
- Проектные снапшоты (SHA-256):
  - `dsh-runtime` (p2p `dsh-runtime`): snapshot `3dcd79116d19875276d883534bb5e40008b0ea58a9df094c41069f4672101007` (rev 1)
  - `dsh-team-context` (p2p `dsh-team-context`): snapshot `65ace659adbe31345472fbc0847edb97dfd1a3d68f63a53338b41b59f64b2775` (rev 1)

## Зафиксированный план и независимый эталон (до запуска)

- **План эксперимента:** Замороженный теоретический план эксперимента (без выполнения кода и без изменения production): 1) На закреплённой ревизии целевых компонентов выделить точку построения производного контекста поверх неизменяемого журнала событий/знаний; 2) Подготовить 30 обезличенных офлайн-траекторий длинного горизонта с замаскированными критичными фактами и независимым answer oracle; 3) Сравнить 4 режима в 3 повторах: без сжатия (baseline), фиксированный порог по длине/токенам, эвристическая детерминированная свёртка по типам шагов (без hidden states) и условный gate с отложенной группировкой; 4) Замерить task completion / held-out recall, долю потерянных фактов (mutation controls), расход токенов, p95 latency, CPU/RAM/IO и корректность rollback.
- **Независимый эталон:** Независимый эталонный дизайн (без проприетарного обученного роутера на скрытых состояниях): двухуровневая архитектура, где исходный журнал событий, результаты инструментов и записи provenance остаются строго неизменными (append-only). Над ним работает чистый детерминированный построитель производного контекста (derived view): защищённые сегменты (authority-метки, активные ограничения, недавние tool-выводы) маркируются как KEEP, а завершённые вспомогательные фрагменты сворачиваются только при превышении порога длины сегмента и общего бюджета токенов, с обязательным указателем на исходные ID событий для обратимого восстановления (rollback).
- **Критерии приёмки и guards:** 1) Сохранение качества решения задач (task completion / held-out recall) не ниже baseline без сжатия (допустимое отклонение ≤ 1 п.п., отсутствие регрессии на security/critical-fact поднаборе); 2) 100% сохранение неизменности исходного журнала событий, tool-результатов и authority/provenance-меток (0 утечек или перезаписей immutable events); 3) Снижение числа активных токенов контекста не менее чем на 25% относительно режима без сжатия при отсутствии роста p95 latency и стоимости (API + CPU/RAM/IO) на 30+ обезличенных офлайн-траекториях в 3 повторах; 4) Детерминированный rollback к полному derived-состоянию из исходного журнала при провале контрольных проверок.

## Офлайн-эксперимент (rootless Podman, network=none)

- Эксперимент не запускался (`NOT_RUN` / `NEEDS_PROJECT_EVIDENCE`): NO_AUTHOR_CHECKOUT_AND_MISSING_TARGET_EVIDENCE: local_author_checkout is empty (no runnable author implementation or offline inputs on disk for Podman), hidden-state representation model access is unavailable for closed APIs, and target repo@SHA integration seams and baselines are unverified (BLOCKED: MEASUREMENT_MISSING).

## Независимое ревью

- Ревьюер: `p2p-independent-reviewer` (изолированный read-only агент `research`)
- Заключение: Независимая проверка исследования statecomp (arXiv:2609.27298v1) по проектам dsh-runtime и dsh-team-context пройдена (review_decision: pass для обоих проектов). Все цитаты дословно подтверждены, выводы о статусе needs_evidence обоснованы отсутствием кода авторов, недоступностью hidden states в закрытых API, неподтверждёнными точками интеграции и отсутствием зафиксированных baseline. Публичные формулировки не нарушают границу public/private. Так как эксперименты в Podman не регистрировались и не запускались (experiment_receipts пуст), verify_experiment установлен в false, итоговый статус — NEEDS_PROJECT_EVIDENCE, обратная ссылка (add_backlink: true) разрешена для обоих кандидатов.

## Матрица исследование → проекты

| Исследование | Целевой проект | Причина соответствия по PROJECT.md | Ограничения | Следующий минимальный тест | Статус доказательности |
| --- | --- | --- | --- | --- | --- |
| [StateComp — State-Conditioned Context Compression](../../studies/statecomp.md) | [dsh-runtime](../../projects/dsh-runtime.md) | Тематическое соответствие по управлению длинным контекстом и латентностью продолжения: StateComp предлагает условное сжатие истории, но требует скрытых состояний модели и не доказывает стабильного роста качества. Для runtime допустима только проверка консервативной свёртки производного контекста поверх неизменяемого журнала событий, при этом конкретная точка интеграции и baseline ещё не подтверждены. | Отсутствует локальный исполняемый код авторов и доступ к hidden-state признакам закрытых LLM API; в статье селективная точность 72.22% достигнута лишь при полноте 0.111%, а на категории Security зафиксировано лёгкое снижение reward. В целевом проекте не подтверждён конкретный extension point в коде, отсутствует зафиксированный baseline для сжатия контекста и не проверена стоимость вычислений и задержки. | Зафиксировать целевой seam в актуальной ревизии runtime, прогнать 30 обезличенных офлайн-траекторий длинного горизонта в 3 повторах с независимым oracle и сравнить режимы: без сжатия, статический порог и консервативная свёртка derived-истории при неизменном исходном журнале событий. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (AUTHOR_STATED) |
| [StateComp — State-Conditioned Context Compression](../../studies/statecomp.md) | [dsh-team-context](../../projects/dsh-team-context.md) | Тематическое соответствие по управляемой консолидации памяти и retrieval: идеи StateComp могут рассматриваться только для производных представлений контекста без изменения канонических записей и метаданных происхождения. Точка подключения и измерительный baseline на целевой ревизии не подтверждены. | Контур знаний отделён от исполнения агентов и не должен автоматически перезаписывать канонические знания или provenance. Отсутствуют локальный код авторов, доступ к hidden states моделей, подтверждённый интерфейс интеграции на актуальном HEAD, а также проект-специфичные held-out наборы и детерминированный oracle для оценки качества retrieval после свёртки. | Подтвердить границу между неизменяемым хранилищем знаний и производным контекстом на фиксированной ревизии, затем выполнить офлайн-оценку на 30 обезличенных сценариях retrieval с независимым oracle, mutation-проверками на потерю критичных фактов и замером held-out recall, false retrievals и задержек. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (AUTHOR_STATED) |

## Ограничения

- Публичный архив не содержит текстов или исходников приватных карточек `project-registry`.
- Положительный статус `paper2project` относится исключительно к проверенному снапшоту и объявленным входам, а не к production-развёртыванию.
