# SWRouter — multi-turn context-aware model routing — оценка применимости Paper2Project (2026-12-13)

- Карточка источника: [swrouter](../../studies/swrouter.md)
- Предшествующий обзор в каталоге: [swrouter-review](../../portfolio/2026-09-03--2026-09-15/review.md)
- Машинный результат: [paper2project JSON](../../data/results/swrouter/2026-12-13-paper2project.json)
- Первоисточник: https://arxiv.org/abs/2609.11414
- Итоговый статус Paper2Project: `NEEDS_PROJECT_EVIDENCE`

## Снапшоты и входные хэши

- `research-hub` HEAD: `1fd1de9be0ead36cbdef61bbe55ade763331c9e2`
- `project-registry` HEAD: `633313a11820f335f6e7bbacfd0a2c8d19df3a6e`
- `paper2project` HEAD: `57991e6681ad683a5be8111b7d470fed5d53625b`
- `job_id`: `job-42eb715bf1d44755`
- `research_snapshot`: `c51f83566958ce172be11b001a9e4544c31896a279d8f461c482f73621897f04`
- `analysis_author`: `p2p-analyst-agent`
- `local_report_sha256`: `85ce82164002db8a26b0d4ab49dd106e50a1bf5fa7561ec015b1f714946c00b9`
- Лицензия источника: UNKNOWN (arXiv preprint v1, https://arxiv.org/abs/2609.11414; лицензия кода не подтверждена)
- Зафиксированная ревизия источника: `arXiv:2609.11414v1 (SHA-256: e24cbce0ffdb95dd18a6e8620439e5c29d3eb5c1e2aa7c985f9cec18668bb825)`
- Версии в каталоге: `arxiv:v1` (https://arxiv.org/pdf/2609.11414;v1)
- Проектные снапшоты (SHA-256):
  - `9router` (p2p `9router`): snapshot `73eb81be5cca14603434d1e952a1540589c88637a441461d43d6c6dc7e32d290` (rev 1)
  - `HermesAgent` (p2p `hermesagent`): snapshot `5c9b731518aeb7c2d1e7e6a768245ddeb8dafcbe16a95da422581f2b51cc55c5` (rev 1)
  - `dsh-runtime` (p2p `dsh-runtime`): snapshot `3dcd79116d19875276d883534bb5e40008b0ea58a9df094c41069f4672101007` (rev 1)

## Зафиксированный план и независимый эталон (до запуска)

- **План эксперимента:** Замороженный теоретический план эксперимента (P2_SHADOW_ROUTER_TEST): на фиксированном наборе из 100 обезличенных multi-turn задач в оффлайн shadow-режиме (без изменения production-маршрутизации и Model Trust) сравнить четыре стратегии: (1) always-strong (эталон), (2) simple last-turn routing, (3) BM25 history windows и (4) Similarity-Contractive Windows при нескольких значениях порога tau. Для каждого прогона фиксировать фактический успех задачи по независимому oracle, соблюдение allowed provider set, полную стоимость с учётом потерь prompt caching при смене модели, p95 задержки (TTFT / continuation time) и число repair turns.
- **Независимый эталон:** Независимая референс-реализация должна быть построена отдельно от авторского кода SWRouter как детерминированный оффлайн-оценщик траекторий: (а) строгий фильтр допустимых провайдеров и минимального уровня Model Trust (hard allowlist до ранжирования), (б) прозрачный калькулятор стоимости с явным моделированием cache hit/miss при переключении модели между ходами, (в) три воспроизводимых бейзлайна (always-strong, last-turn, BM25-окно) на тех же 100 задачах и (г) независимый outcome oracle, проверяющий итоговый артефакт/результат задачи вместо LLM-судьи или метрики самого маршрутизатора.
- **Критерии приёмки и guards:** 1. Независимый outcome oracle подтверждает сохранение фактического task success (не ниже baseline «всегда сильная модель» в пределах согласованного порога деградации, без роста repair turns).
2. Жёсткий инвариант доверия: 0% нарушений allowed provider set и минимального уровня Model Trust.
3. Полная стоимость (с учётом разрушения prompt caching при переключении модели) и задержка p95 TTFT / continuation time статистически значимо не хуже baseline last-turn/BM25 и дают измеримую экономию по сравнению с always-strong.
4. Подтверждены чувствительность порога сходства (tau) на 100 замороженных multi-turn задачах и воспроизводимый shadow-прогон на закреплённой ревизии кода до любых изменений в production.

## Офлайн-эксперимент (rootless Podman, network=none)

- Эксперимент не запускался (`NOT_RUN` / `NEEDS_PROJECT_EVIDENCE`): BLOCKED: NO_LOCAL_AUTHOR_CHECKOUT_OR_OFFLINE_INPUTS (отсутствует локальный авторский checkout SWRouter и замороженный оффлайн-набор из 100 multi-turn задач с независимым oracle)

## Независимое ревью

- Ревьюер: `p2p-independent-reviewer` (изолированный read-only агент `research`)
- Заключение: Независимая проверка исследования swrouter (arXiv:2609.11414v1) по проектам 9router, hermesagent и dsh-runtime пройдена успешно (review_decision: pass для всех трёх проектов). Все цитаты из карточки исследования и PROJECT.md дословно подтверждены и корректно обосновывают оценку needs_evidence (HYPOTHESIS). Граница public/private в публичных формулировках соблюдена. Эксперименты не запускались (отсутствуют локальный авторский checkout SWRouter и замороженный оффлайн-набор из 100 multi-turn задач с независимым oracle), поэтому verify_experiment=false, а итоговый статус по шкале Paper2Project — NEEDS_PROJECT_EVIDENCE с добавлением backlink для всех трёх кандидатов.

## Матрица исследование → проекты

| Исследование | Целевой проект | Причина соответствия по PROJECT.md | Ограничения | Следующий минимальный тест | Статус доказательности |
| --- | --- | --- | --- | --- | --- |
| [SWRouter — multi-turn context-aware model routing](../../studies/swrouter.md) | [9router](../../projects/9router.md) | 9router соответствует профилю исследования как прокси-маршрутизатор LLM-запросов, где возможен выбор модели с учётом многоходового контекста в shadow-режиме. Однако без проверки конкретных точек расширения в коде, соблюдения жёстких ограничений доверия к моделям и влияния на prompt caching статус остаётся требующим доказательств. | Отсутствуют подтверждённые точки интеграции в актуальном коде, лицензионная ясность относительно upstream, базовый измерительный стенд и доказательства сохранения кэша промптов при смене модели. Сильная чувствительность порога сходства (tau) в авторских данных создаёт риск нестабильной маршрутизации. | Провести shadow-тест маршрутизатора на 100 замороженных multi-turn траекториях: сравнить always-strong, last-turn routing, BM25-окна и similarity-окна с фиксацией allowed provider set, стоимости с учётом prompt caching, p95 TTFT и успешности задач по независимому oracle. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (HYPOTHESIS) |
| [SWRouter — multi-turn context-aware model routing](../../studies/swrouter.md) | [HermesAgent](../../projects/HermesAgent.md) | Шлюз HermesAgent потенциально может использовать контекстно-зависимую маршрутизацию для многоходовых пользовательских и cron-сессий, однако сам репозиторий хранит конфигурацию и профили живого окружения, а не исходный код движка маршрутизации. Для подтверждения применимости необходимы проверка контракта шлюза и оффлайн-оценка на обезличенных траекториях. | Проект представляет собой эксплуатационную конфигурацию шлюза, а не библиотеку с явным API маршрутизатора; отсутствуют базовые метрики многоходовых диалогов, изоляция от пользовательских данных и подтверждённый контракт перехвата выбора модели. | Выделить обезличенный набор из 100 замороженных multi-turn сессий шлюза и в оффлайн shadow-сравнении оценить, улучшает ли оконная сегментация выбор модели без роста числа repair turns и без нарушения политик доступа провайдеров. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (HYPOTHESIS) |
| [SWRouter — multi-turn context-aware model routing](../../studies/swrouter.md) | [dsh-runtime](../../projects/dsh-runtime.md) | dsh-runtime управляет многоходовым циклом агента и потреблением токенов, что делает его релевантным для проверки контекстно-зависимой маршрутизации моделей. При этом применимость не доказана: отсутствуют замеры на реальных агентных траекториях с учётом prompt caching и подтверждённая точка подключения в runtime без изменения Model Trust. | Авторы SWRouter не доказали экономию на multi-agent или SQL-траекториях; переключение модели внутри agent loop способно разрушать cached prompt prefix, увеличивать repair turns и нарушать Model Trust. Отсутствует подтверждённая точка интеграции и базовый прогон на HEAD. | На 100 замороженных multi-turn траекториях агентного цикла провести оффлайн shadow-сравнение always-strong, last-turn routing, BM25-окон и similarity-окон с измерением итогового успеха задач, стоимости с учётом prompt caching, p95 continuation time и числа repair turns. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (HYPOTHESIS) |

## Ограничения

- Публичный архив не содержит текстов или исходников приватных карточек `project-registry`.
- Положительный статус `paper2project` относится исключительно к проверенному снапшоту и объявленным входам, а не к production-развёртыванию.
