# REVA — Reusable Evidence View Aggregation — оценка применимости Paper2Project (2026-12-13)

- Карточка источника: [reva](../../studies/reva.md)
- Предшествующий обзор в каталоге: [reva-review](../../portfolio/2026-09-03--2026-09-15/review.md)
- Машинный результат: [paper2project JSON](../../data/results/reva/2026-12-13-paper2project.json)
- Первоисточник: https://arxiv.org/abs/2609.11209
- Итоговый статус Paper2Project: `NEEDS_PROJECT_EVIDENCE`

## Снапшоты и входные хэши

- `research-hub` HEAD: `1fd1de9be0ead36cbdef61bbe55ade763331c9e2`
- `project-registry` HEAD: `633313a11820f335f6e7bbacfd0a2c8d19df3a6e`
- `paper2project` HEAD: `57991e6681ad683a5be8111b7d470fed5d53625b`
- `job_id`: `job-9cd5b3486c854a2c`
- `research_snapshot`: `b78c507dd78257458ed3441857ec27d97bbc16b06a2a1e702cc37e00eead33f9`
- `analysis_author`: `p2p-analyst-agent`
- `local_report_sha256`: `c4cb44c17bcb04548807355139c1794baee7db6bcf4135451d359fcf730ee1fd`
- Лицензия источника: UNKNOWN (arXiv v1 manuscript; no local author checkout or redistribution license verified)
- Зафиксированная ревизия источника: `arXiv:2609.11209v1 (SHA-256: a1779977061cc77485478e6567ec6d98c44852f5059a4cb0e77b6ba88244d601)`
- Версии в каталоге: `arxiv:v1` (https://arxiv.org/pdf/2609.11209;v1)
- Проектные снапшоты (SHA-256):
  - `Wiki_PG` (p2p `wiki-pg`): snapshot `4d7f245b9d194842fd171da320a9f910d231ecc57e222b923737b9146d6b9e1d` (rev 1)
  - `dsh-team-context` (p2p `dsh-team-context`): snapshot `65ace659adbe31345472fbc0847edb97dfd1a3d68f63a53338b41b59f64b2775` (rev 1)

## Зафиксированный план и независимый эталон (до запуска)

- **План эксперимента:** Замороженный план эксперимента (без запуска кода): сформировать контрольный набор из минимум 50 вопросов с повторным обращением к документам (с раздельными стратами для частых вопросов и редких исключений); зафиксировать привязку кандидатных фрагментов к пути, SHA-256 и диапазону строк; сравнить базовые методы (prefix/head-N, BM25 rerank, summary, простой span provenance proxy) и добавлять REVA только при наличии контролируемых attention signals целевого генератора. Измерять held-out correctness, source-verified citations, суммарные online + indexing токены, RAM и latency.
- **Независимый эталон:** Независимый эталон (reference design) строится на детерминированном конвейере без закрытых API-трасс: (1) лексическое ранжирование BM25 с обязательной проверкой целостности фрагмента по SHA-256 и точному совпадению строк; (2) стратифицированный оракул, раздельно оценивающий частые шаблонные запросы и редкие исключения с пересекающейся лексикой; (3) строгий fallback на штатное ранжирование при изменении хеша, пути документа или отсутствии сохранённых оценок.
- **Критерии приёмки и guards:** Критерии приёмки эксперимента: (1) на held-out наборе из 50+ вопросов с повторным обращением к документам проверяемый метод превосходит или не уступает BM25 rerank, prefix/head-N, summary и простому span-provenance proxy по held-out correctness и доле source-verified цитат; (2) не наблюдается деградации на редких исключениях (rare-exception recall) при добавлении сохранённых оценок к лексическому сигналу; (3) суммарные online + indexing токены, задержка materialization (p95 latency) и объём RAM score store укладываются в заданный бюджет без нарушения инвариантов версионирования документов (привязка к пути, SHA-256 и диапазону строк с fallback на штатное ранжирование).

## Офлайн-эксперимент (rootless Podman, network=none)

- Эксперимент не запускался (`NOT_RUN` / `NEEDS_PROJECT_EVIDENCE`): NO_RUNNABLE_AUTHOR_CHECKOUT_AND_NO_ATTENTION_SIGNALS: local_author_checkout is empty, no offline benchmark inputs exist for Podman on disk, and REVA requires target-generator attention traces unavailable in closed-API project setups.

## Независимое ревью

- Ревьюер: `p2p-independent-reviewer` (изолированный read-only агент `research`)
- Заключение: Независимая проверка исследования REVA (arXiv:2609.11209v1) по проектам wiki-pg и dsh-team-context пройдена (pass). Все цитаты дословно совпадают с контекстом источников и корректно обосновывают статус needs_evidence (HYPOTHESIS). Утечек секретов, приватных деталей и локальных путей в публичных полях нет. Эксперименты в Podman не выполнялись (experiment_receipts пуст), поэтому verify_experiment=false, а итоговый статус обоих проектов и исследования в целом — NEEDS_PROJECT_EVIDENCE.

## Матрица исследование → проекты

| Исследование | Целевой проект | Причина соответствия по PROJECT.md | Ограничения | Следующий минимальный тест | Статус доказательности |
| --- | --- | --- | --- | --- | --- |
| [REVA — Reusable Evidence View Aggregation](../../studies/reva.md) | [Wiki_PG](../../projects/Wiki_PG.md) | Проект индексирует базу знаний PostgreSQL с использованием BM25 и векторного поиска через локальные MCP-инструменты, что делает гипотезу повторно используемых представлений (reusable evidence views) релевантной для повторяющихся запросов к документации и снимкам состояния. Однако без доступа к attention traces генератора применим только proxy-подход с привязкой оценок к версии и SHA-256 документа. | Для оригинального механизма REVA требуются attention traces целевого генератора, недоступные при работе через закрытые API. В уже проведённом синтетическом стенде вместо весов внимания использовался счётчик выбора фрагментов, не измерялись качество итоговых ответов LLM, задержка и расход токенов, а выигрыш на частых вопросах полностью нивелировался потерей точности на редких исключениях. | На размеченном корпусе документации и инцидентов измерить отдельно частые запросы и редкие исключения, сравнив гибридное добавление сохранённых оценок к лексическому сигналу (BM25) с полным переупорядочиванием и контрольными базовыми методами. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (HYPOTHESIS) |
| [REVA — Reusable Evidence View Aggregation](../../studies/reva.md) | [dsh-team-context](../../projects/dsh-team-context.md) | Контур командных знаний и retrieval при повторном обращении к навыкам и learnings тематически соответствует задаче управляемых reusable evidence views. При этом в текущем контуре отсутствуют сигналы внимания генератора и локальный held-out oracle, поэтому REVA остаётся гипотезой уровня P2 с условным соответствием. | Контур знаний отделён от исполнения агентов и маршрутизации моделей, поэтому не имеет прямого доступа к attention traces генератора. Любая смена модели, токенизатора или корпуса делает сохранённый score store несовместимым, а последний зафиксированный прогон CI в репозитории завершился с ошибкой. | После восстановления CI и выделения локального held-out набора повторяющихся запросов к знаниям команды провести сравнение базовых методов (prefix/head-N, BM25 rerank, summary, span provenance proxy) без привлечения attention traces. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (HYPOTHESIS) |

## Ограничения

- Публичный архив не содержит текстов или исходников приватных карточек `project-registry`.
- Положительный статус `paper2project` относится исключительно к проверенному снапшоту и объявленным входам, а не к production-развёртыванию.
