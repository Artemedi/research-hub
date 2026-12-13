# KVSET — The KV Cache Working Set — оценка применимости Paper2Project (2026-12-13)

- Карточка источника: [kvset](../../studies/kvset.md)
- Предшествующий обзор в каталоге: [fulltext-kvset-2026-11-05](../../reviews/kvset/2026-11-05-full-text.md)
- Машинный результат: [paper2project JSON](../../data/results/kvset/2026-12-13-paper2project.json)
- Первоисточник: https://arxiv.org/abs/2609.27746
- Итоговый статус Paper2Project: `BENEFIT_CRITERIA_MET`

## Снапшоты и входные хэши

- `research-hub` HEAD: `1fd1de9be0ead36cbdef61bbe55ade763331c9e2`
- `project-registry` HEAD: `633313a11820f335f6e7bbacfd0a2c8d19df3a6e`
- `paper2project` HEAD: `57991e6681ad683a5be8111b7d470fed5d53625b`
- `job_id`: `job-92bd58b67a7042d4`
- `research_snapshot`: `6a7220661b6b2de0be1ee3bde89bbf944c515470bd9034cae7bf4c21dbc7847a`
- `analysis_author`: `p2p-analyst-agent`
- `local_report_sha256`: `4ac2e1e86a9a44c7843440a140a926f79d7ae88bd0f26d4adf50e9b06298c40a`
- Лицензия источника: MIT root LICENSE; Apache-2.0 source notices
- Зафиксированная ревизия источника: `fab8ac99017e4ca6f22c811ee874b72a2e1a7296`
- Версии в каталоге: `The card records a historical source review but does not pin the paper version; the cited local archive commit is the review-record revision, not the source version.` (https://arxiv.org/abs/2609.27746), `arxiv:v1` (https://arxiv.org/pdf/2609.27746v1)
- Проектные снапшоты (SHA-256):
  - `dsh-paper2agent` (p2p `dsh-paper2agent`): snapshot `61f7cc6367553cd27732d9c2514e2a144e618cda94b055ed39f100cfd23dd723` (rev 2)

## Зафиксированный план и независимый эталон (до запуска)

- **План эксперимента:** Замороженный план project_benefit для целевого проекта dsh-paper2agent предусматривает последовательный офлайн-запуск двух свежих несетевых rootless Podman-контейнеров (--network=none, --read-only, --cap-drop=ALL, образ localhost/dsh-paper2agent-kvset:pilot, лимиты 120 с / 1024 МБ ОЗУ / 2 CPU / 128 PIDs) над read-only снапшотом оригинального кода kv_cache_capacity_estimator на ревизии fab8ac99017e4ca6f22c811ee874b72a2e1a7296 и замороженными синтетическими JSONL-трассами. В рукаве Baseline запускается python3 src/token_ids_replay.py /input/baseline.jsonl --kv-bytes-per-token 10 --page-size 1 --capacities 60B --warm-up-percent 0 --out-format json > /output/result.json; в рукаве Candidate та же команда выполняется на /input/candidate.jsonl (перестановка стабильного префикса в начало запроса). Оба запуска выполняются до сравнения, а хост-компаратор проверяет запечатанный JSON-вывод вне контейнеров.
- **Независимый эталон:** Независимый эталон (SHA-256 d68f88917056f46868c0c492d8b0a06a5c70fabfd1d8f8b4da9e68121d85f762), вычисленный и привязанный к хэшам source_tree и input_tree до выполнения контейнеров, основан на точном ручном расчёте (hand calculation) для page-granular LRU prefix-кэша ёмкостью 60B (6 страниц по 10 Б на токен при page_size=1 и warm_up_percent=0). На входной трассе Baseline два запроса с несовпадающими начальными токенами порождают 6 различных префиксных цепочек страниц и дают 0 попаданий (page_hits=0) и 6 промахов (page_misses=6). На трассе Candidate вынесение общего двухтокенного префикса в начало обоих запросов позволяет второму запросу повторно использовать 2 закэшированные страницы в 6-страничном LRU-кэше, что даёт ровно 2 попадания (page_hits=2) и 4 промаха (page_misses=4).
- **Критерии приёмки и guards:** Оба контейнера (baseline и candidate) должны завершиться с exit_code=0, без таймаутов, ошибок лимитов вывода или нарушений изоляции, и записать валидный JSON-отчёт (/output/result.json). Извлекаемые значения должны точно (comparison=exact) совпасть с замороженным эталоном: prefix_page_hits (results.0.page_hits) == 0 в baseline и 2 в candidate; page_misses (results.0.page_misses) == 6 в baseline и 4 в candidate. Критерий пользы (benefit): рост prefix_page_hits не менее чем на min_delta=2 при обязательном защитном ограничении (guard) page_misses <= 4 в candidate. Обязательны подтверждение Git-ревизии fab8ac99017e4ca6f22c811ee874b72a2e1a7296 и сохранение запечатанных SHA-256 хэшей source_tree, input_tree, артефактов результата и эталона. Выполнение всех критериев подтверждает воспроизводимость и эффект исключительно на заявленных синтетических трассах перестановки префикса, а не пользу в production-инференсе.
- **SHA-256 файла эталона:** `d68f88917056f46868c0c492d8b0a06a5c70fabfd1d8f8b4da9e68121d85f762`

## Офлайн-эксперимент (rootless Podman, network=none)

- Эксперимент `exp-c42b4c2903214dbf` (project `dsh-paper2agent`, kind `project_benefit`, image `localhost/dsh-paper2agent-kvset:pilot`):
  - `plan_sha256`: `9fb2cbeaed79ae68a2d325371ef823dc64f6d000b0a93a9a986bf13c51c8127a`, `head_matches`: `True`
  - `source_tree` SHA-256: `c538384dcf827d915056400530d8d6b2cc8bb0894c1f9e0ee2d19eae1769c220`
  - `input_tree` SHA-256: `228b89c8534510a5d550c4d044297a157b297a64bca78cea4de29984b55367b9`
  - `reference_sha256`: `d68f88917056f46868c0c492d8b0a06a5c70fabfd1d8f8b4da9e68121d85f762`
  - Прогон `run-75cdde8aa1be4690`: status `PASS`, reproduced `True`, image_id `e46c7c6548347b46a317b2e40d07a599e1f0d18e6497aad81b5f04f89115afec`, sealed `02410e8f3203270ae0d7673ca5f55d12659fbd4cbe1236293d7d86f599925dcf`
    - Arm `baseline`: exit `0`, `result_sha256`: `fb58cb223ec93ead543a106a6ede0350523a7a5540bd7c1c8a69df9c34d2201f`, `stdout_sha256`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`, seconds: `0.333`
    - Arm `candidate`: exit `0`, `result_sha256`: `a69abafe7152288bae4837ed811faddb04418465794dbb38c9a22d229c411121`, `stdout_sha256`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`, seconds: `0.331`
    - Проверки метрик: `4/4` passed
    - Benefit check (`prefix_page_hits`): met=`True`, delta=`2` (min `2`)

## Независимое ревью

- Ревьюер: `p2p-independent-reviewer` (изолированный read-only агент `research`)
- Заключение: Независимое ревью исследования kvset завершено со статусом BENEFIT_CRITERIA_MET (review_decision="pass", verify_experiment=false, add_backlink=true для dsh-paper2agent). Анализ полностью опирается на дословные цитаты снапшотов исследования и проекта, честно фиксирует роль RESEARCH_TOOL_ONLY / NO_RUNTIME_FIT и соблюдает границу публичности без утечки локальных путей, секретов и закрытых деталей PROJECT.md. Офлайн-эксперимент project_benefit (exp-c42b4c2903214dbf, run-75cdde8aa1be4690) в rootless Podman корректно воспроизвёл ручной независимый эталон kvset-ref.json на пинованной ревизии fab8ac99017e4ca6f22c811ee874b72a2e1a7296 со всеми запечатанными SHA-256 хэшами и прошёл все проверки и guard-ограничения. Однако в аттестации пользы для проекта (verify_experiment=true / BENEFIT_DEMONSTRATED) отказано, поскольку использованы только 2-запросные синтетические трассы демонстрационного стенда kvset-demo, не представляющие реальные данные dsh-paper2agent, и не проверены ни сама обёртка experiments/kvset (с учётом отличия run.py от исторического архива), ни требуемое сравнение с независимым LRU-симулятором по ошибке ёмкости и затратам CPU/RAM/IO.

## Матрица исследование → проекты

| Исследование | Целевой проект | Причина соответствия по PROJECT.md | Ограничения | Следующий минимальный тест | Статус доказательности |
| --- | --- | --- | --- | --- | --- |
| [KVSET — The KV Cache Working Set](../../studies/kvset.md) | [dsh-paper2agent](../../projects/dsh-paper2agent.md) | Проект dsh-paper2agent представляет собой исследовательский конвейер и уже включает принятый офлайн-инструмент анализа токенизированных трасс KVSET (experiments/kvset, kvset_analyze_token_trace и демонстрационный стенд examples/kvset-demo) в статусе read-only инструмента планирования KV-ёмкости, а не production-оптимизации runtime. Верифицированный офлайн-эксперимент project_benefit в rootless Podman проверяет оригинальный симулятор на пинованной ревизии fab8ac99017e4ca6f22c811ee874b72a2e1a7296 на синтетических трассах перестановки префикса, подтверждая воспроизводимое выполнение и ожидаемое увеличение prefix page hits по сравнению с baseline на этих объявленных входах. | Метод моделирует исключительно page-granular LRU и KV-кэш full-attention слоёв без учёта гибридных моделей (SWA/Mamba), скрытых облачных кэшей и реальной латентности или стоимости GPU. Исполняемый прогон project_benefit использует короткие синтетические трассы перестановки префикса при условной параметризации (10 Б/токен, page_size=1, ёмкость 60B), что не отражает реальный serving-трафик. Сам проект dsh-paper2agent является исследовательским инструментом и не представляет собой LLM inference runtime; кроме того, для реального применения отсутствуют обезличенные операционные token-ID трассы, калибровка KV bytes-per-token, независимые замеры CPU/RAM/IO и повторная приёмка текущего состояния пакета после расхождения run.py с историческим архивом. | После прогона синтетического контроля в Podman не переносить вывод на production-нагрузки; при появлении целевого serving-стека собрать 2–3 обезличенные token-ID трассы (плюс контрольные случайные префиксы) и сравнить kvset_analyze_token_trace с независимым LRU-симулятором по ошибке оценки ёмкости и затратам CPU/RAM/IO на >=3 повторах, а при обновлении пакета в dsh-paper2agent оформить новую приёмку архива под актуальным SHA-256. | PAPER2PROJECT_BENEFIT_CRITERIA_MET (VERIFIED) |

## Ограничения

- Публичный архив не содержит текстов или исходников приватных карточек `project-registry`.
- Положительный статус `paper2project` относится исключительно к проверенному снапшоту и объявленным входам, а не к production-развёртыванию.
