# Drift Inspector — Atomic Contribution Claims for Scientific Drift — оценка применимости Paper2Project (2026-12-13)

- Карточка источника: [drift-inspector](../../studies/drift-inspector.md)
- Предшествующий обзор в каталоге: [drift-inspector-20261113](../../reviews/drift-inspector/2026-11-13.md)
- Машинный результат: [paper2project JSON](../../data/results/drift-inspector/2026-12-13-paper2project.json)
- Первоисточник: https://aclanthology.org/2026.emnlp-demos.13/
- Итоговый статус Paper2Project: `NEEDS_PROJECT_EVIDENCE`

## Снапшоты и входные хэши

- `research-hub` HEAD: `1fd1de9be0ead36cbdef61bbe55ade763331c9e2`
- `project-registry` HEAD: `633313a11820f335f6e7bbacfd0a2c8d19df3a6e`
- `paper2project` HEAD: `57991e6681ad683a5be8111b7d470fed5d53625b`
- `job_id`: `job-60e4521490014047`
- `research_snapshot`: `2db74e68c4025f6412f26af9f5bd63197ee30a93bd585529f494429bfe97d477`
- `analysis_author`: `p2p-analyst-agent`
- `local_report_sha256`: `1ff1a2829079f39aea19f1e8b6aecb9f03534cafb80ce67d45324c36b55a3c56`
- Лицензия источника: MIT (code), CC BY 4.0 (claim data)
- Зафиксированная ревизия источника: `6c643d6ebfaa771d01c743d921dac839dd771c40`
- Версии в каталоге: `arxiv:2609.39710` (https://arxiv.org/abs/2609.39710), `6c643d6ebfaa771d01c743d921dac839dd771c40` (https://github.com/Hamyrappy/drift-inspector/tree/6c643d6ebfaa771d01c743d921dac839dd771c40)
- Проектные снапшоты (SHA-256):
  - `dsh-paper2agent` (p2p `dsh-paper2agent`): snapshot `61f7cc6367553cd27732d9c2514e2a144e618cda94b055ed39f100cfd23dd723` (rev 2)
  - `Wiki_PG` (p2p `wiki-pg`): snapshot `4d7f245b9d194842fd171da320a9f910d231ecc57e222b923737b9146d6b9e1d` (rev 1)

## Зафиксированный план и независимый эталон (до запуска)

- **План эксперимента:** Замороженный план эксперимента (без запуска на текущем шаге из-за отсутствия локального checkout и offline-данных): (1) Шаг A — детерминированное воспроизведение paper-level prevalence и динамики по опубликованному EMNLP CSV (4 488 статей, 16 576 ACC, 80 кластеров, 36,08% noise) в изолированном Podman-контейнере без сети; (2) Шаг B — формирование открытого междисциплинарного набора 1 000–3 000 метаданных и аннотаций (включая подмножество по базам данных/DBA) с frozen test split и независимой разметкой 100–150 ACC, включая noise и искусственные негативные контроли; (3) Шаг C — A/B-сравнение базового поиска (BM25/текущий shortlist) и ACC-конвейера с добавленным порогом min-similarity abstention и отдельной очередью unclustered discovery на идентичном открытом корпусе.
- **Независимый эталон:** Независимый референсный контур оценки строится на трёх опорах: (1) детерминированный статистический baseline — воспроизведение подсчётов уникальных paper_id по годам и кластерам без участия LLM; (2) базовый retrieval-контур — лексический поиск (BM25 / ключевые слова) и существующий shortlist на том же frozen split открытых метаданных; (3) независимая слепая разметка подвыборки (100–150 ACC с negative controls и noise-элементами) для оценки inter-rater reliability, precision@K, recall@K, доли forced assignment и стоимости ресурсов, без использования авторского LLM-judge в качестве единственного оракула.
- **Критерии приёмки и guards:** Go: (1) независимое воспроизведение paper-level prevalence и динамики по опубликованному EMNLP CSV (4 488 статей, 16 576 ACC, 80 кластеров, 36,08% noise) в пределах нулевого расхождения счётчиков; (2) измеренный прирост recall@K при подборе релевантных статей для портфельных задач относительно baseline (BM25/текущий shortlist) на 1 000–3 000 открытых метаданных/аннотаций без деградации precision выше заранее заданного порога; (3) введение min-similarity abstention (UNASSIGNED / NEEDS_REVIEW) и отдельной очереди для noise ACC (36,08%) без принудительного назначения в ближайший центроид; (4) подтверждённая стоимость (token/cost, latency, CPU/RAM/IO) и отсутствие утечек закрытых данных во внешние endpoints; (5) ни один abstract-only результат не повышается выше статуса SCREENED без обязательного full-text gate. No-go: рост ложных назначений, потеря редких тем в шуме, отсутствие статистически значимого прироста над baseline или превышение бюджета вычислений.

## Офлайн-эксперимент (rootless Podman, network=none)

- Эксперимент не запускался (`NOT_RUN` / `NEEDS_PROJECT_EVIDENCE`): NO_LOCAL_AUTHOR_CHECKOUT_OR_OFFLINE_INPUTS: отсутствует локальный author checkout Hamyrappy/drift-inspector@6c643d6ebfaa771d01c743d921dac839dd771c40 и подготовленные offline-данные для запуска в изолированном Podman-контуре.

## Независимое ревью

- Ревьюер: `p2p-independent-reviewer` (изолированный read-only агент `research`)
- Заключение: Независимая проверка пакета анализа для исследования drift-inspector (rev 6c643d6ebfaa771d01c743d921dac839dd771c40, job-60e4521490014047) завершена: оба проектных разбора (dsh-paper2agent и wiki-pg) получили decision=pass. Все цитаты дословно совпадают с citation_context, публичные формулировки не раскрывают приватных деталей, а статус обоих проектов и общий статус зафиксированы как NEEDS_PROJECT_EVIDENCE при verify_experiment=false из-за отсутствия локального author checkout и offline-данных для запуска в Podman.

## Матрица исследование → проекты

| Исследование | Целевой проект | Причина соответствия по PROJECT.md | Ограничения | Следующий минимальный тест | Статус доказательности |
| --- | --- | --- | --- | --- | --- |
| [Drift Inspector — Atomic Contribution Claims for Scientific Drift](../../studies/drift-inspector.md) | [dsh-paper2agent](../../projects/dsh-paper2agent.md) | Метод Atomic Contribution Claims (ACC) применим исключительно как вспомогательный upstream-слой discovery и первичного скрининга литературы до обязательной full-text проверки. Он не может управлять вердиктами о пригодности исследования для проекта и не отменяет требование анализа полного текста, авторского кода и ручного подтверждения. | Извлечение ACC работает только по заголовкам и аннотациям, поэтому не заменяет обязательный full-text gate. В авторском коде 36,08% ACC уходят в шум HDBSCAN, assign.py назначает ближайший центроид без порога abstention, а ablation LLM-judge остановилась на 14/600 вызовов. Локальный checkout и offline-данные для запуска в Podman отсутствуют, проектный A/B не проводился. | Подготовить изолированный воспроизводимый пакет на 1 000–3 000 открытых метаданных/аннотаций, разметить 100–150 независимых ACC (включая noise и negative controls) и провести A/B-сравнение BM25/текущего shortlist против ACC с порогом abstention и отдельной очередью outlier rescue. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (HYPOTHESIS) |
| [Drift Inspector — Atomic Contribution Claims for Scientific Drift](../../studies/drift-inspector.md) | [Wiki_PG](../../projects/Wiki_PG.md) | Проект является лишь потенциальным downstream-потребителем внешней научной подборки по тематике PostgreSQL/DBA, а не носителем самого конвейера кластеризации. Прямое встраивание Drift Inspector в runtime нецелесообразно; возможна только косвенная польза через отдельный открытый discovery-слой при условии калибровки порога отказа (abstention) для домена баз данных. | Корпус Drift Inspector обучен и проверен на ML/CV/NLP публикациях (EMNLP/атлас 2018–2026), тогда как перенос на тематику PostgreSQL/DBA не тестировался. Отсутствие min-similarity abstention в assign.py приведёт к ложному привязыванию узкоспециализированных DBA-работ к посторонним кластерам. Внешние LLM-вызовы недопустимы для закрытых или чувствительных данных. | Сформировать открытую выборку публикаций по базам данных и PostgreSQL без закрытых материалов, проверить частоту forced assignment при переносе на домен DBA и сравнить ACC-discovery с базовым поиском по ключевым словам/BM25. | DEFERRED / PAPER2PROJECT_NEEDS_PROJECT_EVIDENCE (HYPOTHESIS) |

## Ограничения

- Публичный архив не содержит текстов или исходников приватных карточек `project-registry`.
- Положительный статус `paper2project` относится исключительно к проверенному снапшоту и объявленным входам, а не к production-развёртыванию.
