# CERA-MoA — Adaptive Multi-Agent Routing — оценка применимости Paper2Project (2026-12-13)

- Карточка источника: [cera-moa](../../studies/cera-moa.md)
- Предшествующий обзор в каталоге: [cera-moa-full-text-2026-11-05](../../reviews/cera-moa/2026-11-05-full-text.md)
- Машинный результат: [paper2project JSON](../../data/results/cera-moa/2026-12-13-paper2project.json)
- Первоисточник: https://arxiv.org/abs/2609.18779
- Итоговый статус Paper2Project: `NOT_APPLICABLE`

## Снапшоты и входные хэши

- `research-hub` HEAD: `1fd1de9be0ead36cbdef61bbe55ade763331c9e2`
- `project-registry` HEAD: `633313a11820f335f6e7bbacfd0a2c8d19df3a6e`
- `paper2project` HEAD: `57991e6681ad683a5be8111b7d470fed5d53625b`
- `job_id`: `job-2b741c2f4bd34fd5`
- `research_snapshot`: `11dd1989f64c79a318f51fec6cc69fcedfe30b6865ce66674ac83d8473b87910`
- `analysis_author`: `p2p-analyst-agent`
- `local_report_sha256`: `01d0a2a2cdac953b1f2cca6e9849c5bb32e4987166c07c7440ff8b1ba3e67c59`
- Лицензия источника: UNKNOWN (not specified in arXiv HTML; author training code repository not linked)
- Зафиксированная ревизия источника: `arXiv:2609.18779v1 (HTML SHA-256: 13f6536287ff7ebec0a21663f4d21fc61ce05c82d14ab14448f4080bed18bf0f)`
- Версии в каталоге: `The cited card/review does not pin an explicit arXiv version or source revision.` (https://arxiv.org/abs/2609.18779), `arxiv:v1` (https://arxiv.org/html/2609.18779v1)
- Проектные снапшоты (SHA-256):
  - `developer-safe-dotnet-core` (p2p `developer-safe-dotnet-core`): snapshot `c725cd0be6a891ad551e35b51cac3e4f5149d37281fb6e3e871f762d9f87ccaf` (rev 1)

## Зафиксированный план и независимый эталон (до запуска)

- **План эксперимента:** Замороженный теоретический план эксперимента (при появлении согласованного владельцем self-hosted trainable backend): зафиксировать ревизию backend и held-out датасет; реализовать или подключить извлечение промежуточных hidden states начального запроса, predictor/target головы для оценки familiarity и кумулятивно-пороговый отбор минимального префикса экспертов (с UCB/entropy только на обучении и отключением при инференсе). Провести парное сравнение режимов static routing, fixed Top-1, fixed Top-2 и learned cumulative-threshold routing, измеряя качество ответов, среднее число токенов, долю активных экспертов, p95 latency и расход VRAM/GPU-часов.
- **Независимый эталон:** Независимый эталонный дизайн состоит из двух уровней: (1) детерминированный синтетический верификатор контракта маршрутизации — независимая реализация правила f_i(q)=exp(-lambda * d_i(q)), упорядочивания по priority, отбора минимального префикса до достижения порога tau, стабильного разрешения равенств и fallback на всю популяцию с перекрёстной сверкой дайджеста на 10 000 сценариев; (2) арифметическая перепроверка сводных таблиц статьи (средние OOD-метрики и процент снижения числа токенов). Данный эталон проверяет только логику контракта маршрутизации и табличную арифметику и не заменяет научную репликацию RL-обучения.
- **Критерии приёмки и guards:** 1. Наличие согласованного владельцем self-hosted trainable LLM backend с доступом к промежуточным hidden states, несколькими LoRA/open-weight политиками и выделенным GPU-бюджетом.
2. Наличие проверяемого training-кода и воспроизводимого held-out benchmark (фиксированные backend@SHA и датасет).
3. На held-out наборе learned cumulative-threshold маршрутизация должна превосходить или не уступать baseline (static, fixed Top-1, fixed Top-2) по качеству при измеренном снижении числа токенов/активных экспертов и приемлемом p95 latency overhead.
4. Независимый оракул контракта маршрутизации должен подтверждать 100% детерминированное соблюдение порогового отбора префикса, стабильности tie-breaking и fallback на всю популяцию.

## Офлайн-эксперимент (rootless Podman, network=none)

- Эксперимент не запускался (`NOT_RUN` / `NOT_APPLICABLE`): BLOCKED: NO_LOCAL_AUTHOR_CHECKOUT_AND_NO_TRAINABLE_BACKEND (arXiv:2609.18779v1 HTML lacks training-code repository/checkpoints; no runnable local author checkout or GPU/trainable multi-agent LLM backend in portfolio)

## Независимое ревью

- Ревьюер: `p2p-independent-reviewer` (изолированный read-only агент `research`)
- Заключение: Независимая проверка исследования cera-moa (arXiv:2609.18779v1) по проекту developer-safe-dotnet-core пройдена (review_decision: pass). Все цитаты подтверждены дословным контекстом, классификация AUTHOR_STATED и отсутствие исполняемого эксперимента из-за отсутствия trainable LLM backend и исходного кода честны и обоснованы. Нарушений границы публичного/приватного контура не выявлено. Итоговый статус: NOT_APPLICABLE.

## Матрица исследование → проекты

| Исследование | Целевой проект | Причина соответствия по PROJECT.md | Ограничения | Следующий минимальный тест | Статус доказательности |
| --- | --- | --- | --- | --- | --- |
| [CERA-MoA — Adaptive Multi-Agent Routing](../../studies/cera-moa.md) | [developer-safe-dotnet-core](../../projects/developer-safe-dotnet-core.md) | Проект представляет собой переиспользуемое доменное и persistence-ядро на .NET и PostgreSQL без собственной инфраструктуры обучения или инференса открытых LLM. Метод CERA-MoA требует совместного RL-обучения маршрутизатора и пула LoRA-специалистов с доступом к внутренним hidden states модели на этапе инференса, поэтому к данному проекту он неприменим. Планируемый в проекте агентный аудит кода находится лишь на стадии проектирования и не опирается на управляемый trainable backend. | У проекта отсутствует доступный репозиторий с исходным кодом (статус профиля авторский, без независимой проверки кода), нет собственного trainable LLM backend, доступа к промежуточным hidden states и GPU-инфраструктуры для RL-дообучения LoRA-специалистов. Кроме того, в самой публикации arXiv:2609.18779v1 не приведена ссылка на тренировочный код и чекпоинты, а метод ограничен одношаговой оценкой исходного промпта. | Предметный эксперимент для данного проекта нецелесообразен до появления собственного trainable LLM backend; при пересмотре в будущем первым шагом требуется получение read-only доступа к исходному репозиторию и проверка наличия управляемой LLM-инфраструктуры. | NO_DIRECT_FIT / PAPER2PROJECT_NOT_APPLICABLE (AUTHOR_STATED) |

## Ограничения

- Публичный архив не содержит текстов или исходников приватных карточек `project-registry`.
- Положительный статус `paper2project` относится исключительно к проверенному снапшоту и объявленным входам, а не к production-развёртыванию.
