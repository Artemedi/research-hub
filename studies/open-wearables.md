# Open Wearables — self-hosted слой носимых медицинских данных и MCP

[Структурированная запись и связи](../catalog/studies/open-wearables.md)

**Тип:** открытый инженерный проект, не медицинское изделие и не независимое клиническое исследование.

**Первоисточники:** [репозиторий Open Wearables](https://github.com/the-momentum/open-wearables), [README на зафиксированном commit e0c0885a](https://github.com/the-momentum/open-wearables/tree/e0c0885a4bd2d413c2e3ec97d29ee8daa13fb182), [LICENSE](https://github.com/the-momentum/open-wearables/blob/e0c0885a4bd2d413c2e3ec97d29ee8daa13fb182/LICENSE).

**Маршрут:** **Добавлен в исследовательский портфель как сильный кандидат для изолированного изучения** (`DOCUMENTED_CANDIDATE / NEEDS_PROJECT_EVIDENCE`). Проект полезен как возможный внешний слой контекста для медицинских и агентных систем. Это не разрешение передавать реальные медицинские данные и не подтверждение клинической пригодности.

**AUTHOR_STATED:** self-hosted REST API и единая схема для wearable/health-app источников, PostgreSQL, Redis, Celery, OAuth и фоновые синхронизации, мобильные SDK, MCP-сервер и исторический backfill. README перечисляет Garmin, Oura, Whoop, Polar, Suunto, Strava, Withings, Ultrahuman, SensorBio, Google Health, HealthKit, Health Connect и Samsung Health. Заявлены sleep/activity/workout, heart rate/HRV/SpO2/weight, nutrition и menstrual данные.

**VERIFIED_LOCAL:** локально проверен commit `e0c0885a4bd2d413c2e3ec97d29ee8daa13fb182`; лицензия MIT; backend требует Python `>=3.14`; `ruff check app scripts tests` прошёл; `pytest --collect-only` собрал 4 974 теста; `compileall` прошёл. Полный запуск тестов не подтверждён, потому что окружение не предоставило Docker socket для `testcontainers`.

**Потенциальный project fit:** TrinMedicalBot — кандидат на read-only адаптер, который подаёт нормализованный wearable-контекст в отдельный слой медицинской маршрутизации после проверки consent, retention, tenant boundary и red-flag oracle. AKUZ — косвенный кандидат для изучения observability/DBA-практик, без найденной точки интеграции с wearable данными.

**Ограничения:** в README прямо указано отсутствие multi-tenancy; MCP-инструменты могут передавать записи провайдеру модели за MCP-клиентом; anonymous usage telemetry включена по умолчанию с opt-out; безопасность OAuth, webhook, retention, deletion, экспортов и provider-specific consent не квалифицирована для PHI. Нет клинической валидации, доказанной пользы для TrinMedicalBot или AKUZ, и независимой проверки всех интеграций.

**Минимальный следующий тест:** зафиксировать релиз и конфигурацию, поднять isolated Compose на синтетическом wearable corpus, проверить OAuth/webhook signature, retention/deletion, tenant isolation и MCP read-only boundary. Затем сравнить для синтетических медицинских кейсов baseline без wearable-контекста и вариант с ним по red-flag recall, unsafe advice rate, routing consistency и p95 latency. Реальные PHI не использовать.

[Датированный инженерный обзор](../reviews/open-wearables/2026-12-27.md) · [Paper2Project](../reviews/open-wearables/2026-12-27-paper2project.md) · [машинный результат](../data/results/open-wearables/2026-12-27-paper2project.json).
