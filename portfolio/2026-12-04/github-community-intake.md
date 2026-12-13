# GitHub Community — intake 25.11–04.12.2026

Девять новых источников и один существующий. Это screening, не полный портфельный обзор и не подтверждение применимости. Проверены GitHub metadata, HEAD SHA и фрагменты pinned README.

Pinned project-registry: [f77fdfc26494](https://github.com/Artemedi/project-registry/tree/f77fdfc26494ecb13523f08f61029a168f3ace40). FileExplorer, ТрейдАгент и Fobos/wg001-net-audit отсутствуют в списке PROJECT.md этой ревизии; до регистрации и проверки target source их связи остаются внешними гипотезами. agent-skills, agent-config и akuzlogparser имеют карточки; implementation seam не проверен. Формальных assessments/backlinks на этапе intake нет.

| Источник | Приоритет | Возможный target (HYPOTHESIS) | Следующий минимальный тест |
| --- | --- | --- | --- |
| [Socktop — удалённый системный монитор](../../studies/socktop.md) | P2 | Fobos / wg001-net-audit (вне pinned registry); DBA diagnostics | Сравнить с текущим мониторингом на изолированной VM: RSS/CPU/IO и network bytes агента, p95 задержки обновления, reconnect; oracle /proc, без открытого внешнего порта. |
| [VaultUI — TUI для HashiCorp Vault](../../studies/vaultui.md) | P3 | NO_CURRENT_CONFIRMED_TARGET; agent-config только при доказанном использовании Vault | Только локальный dev Vault и синтетические секреты: сравнить CLI/TUI по операциям, policy-denied запросам и утечкам в stdout/clipboard; oracle аудит Vault. |
| [Depthline — cross-exchange spot slippage](../../studies/depthline.md) | P1 | ТрейдАгент (вне pinned registry) | Offline replay замороженных synthetic L2 snapshots: buy/sell, partial fill, fees, stale/missing levels; независимый Decimal oracle; сверить объём/сумму/комиссию и reject invalid; не отправлять ордера. |
| [SENTINEL-X — объяснимый fraud risk](../../studies/sentinel-x.md) | P2 | ТрейдАгент (вне pinned registry); sequential-rca как концептуальная аналогия | Сравнить простые правила с гибридной схемой на синтетических временных рядах с размеченными аномалиями: chronological split, PR-AUC, precision/recall, false positive rate и audit reproducibility; отдельно проверить leakage. |
| [9NS — Windows DNS client](../../studies/9ns.md) | P2 | Fobos / wg001-net-audit (вне pinned registry), Windows endpoint | Изолированная Windows VM: controlled DNS fixture, сравнение baseline и candidate, p95 latency, timeout/recovery, отсутствие незапланированных plaintext DNS запросов и восстановление настроек. |
| [BigText — большие текстовые файлы](../../studies/bigtext.md) | P1 | FileExplorer (вне pinned registry); akuzlogparser | Синтетические 1/10/50 GB логи, UTF-8/CRLF, длинные строки и границы блоков: baseline rg/текущий просмотрщик, cold/warm cache, peak RSS, first paint, поиск и oracle по позициям/хешам; три повтора. |
| [LemonSees — безагентный SSH security monitor](../../studies/lemonsees.md) | P1 | Fobos / wg001-net-audit (вне pinned registry) | Fake SSH host/изолированная VM с синтетическими журналами: baseline существующие audit checks, oracle событий и drift, least privilege, host-key mismatch, credential redaction, отказ без повышения привилегий. |
| [SkillDeck — управление агентными навыками](../../studies/skilldeck.md) | P3 | agent-skills; agent-config | Статический анализ модели install/uninstall, collision и symlink handling; при переносимой идее сравнить с текущим каталогом на временных fake HOME: hash/round-trip и отсутствие изменения вне sandbox. |
| [Awesome Codex Subagents — каталог ролей](../../studies/awesome-codex-subagents.md) | P1 | agent-skills (UltraReview); agent-config | Выбрать 2–3 релевантных роли после ручного аудита конфигов; frozen defect corpus, baseline текущие reviewers, одинаковый модельный бюджет, oracle известных дефектов, recall/false positives, независимость и отсутствие расширения permissions. |
| [Chartli](../../studies/chartli.md) | P1 / follow-up | akuzlogparser, akuz-schema-inventory (существующая оценка) | Не дублировать; использовать предыдущие parser/SVG evidence и отдельно проверить CLI, строгий вход и корректность downstream export. |

## Paper2Project — readiness и гейты

- Local tool: Paper2Project 1.0.2, commit 57991e6681ad683a5be8111b7d470fed5d53625b1; selftest PASS 7/7; doctor обнаружил podman. Это readiness инструмента, не результат исследования; запуск контейнера не подтверждён.
- G0: pinned source, licence/dependency review и актуальный registry target; если отсутствует — BLOCKED.
- G1: pinned project source, конкретный seam, baseline и ограничения; текстовая оценка не выше ANALYSIS_ONLY.
- G2: независимый oracle, frozen inputs, offline baseline/candidate, ресурсный бюджет, повторения и критерии до запуска.
- G3: сохранить результаты и hashes, отдельный reviewer, ограниченный verdict. Не переносить PASS на production.

Все девять новых source-to-project экспериментов NOT_RUN; Chartli имеет прежние ограниченные эксперименты, новый follow-up NOT_RUN. Приоритет P1: Depthline, BigText, LemonSees, Awesome Codex Subagents и follow-up Chartli; порядок не является approval.

### Awesome ChatGPT Trading (added 2026-12-13)

- Source card: [Awesome ChatGPT Trading](../../studies/awesome-chatgpt-trading.md); pinned revision [7e7beae](https://github.com/51bodila/awesome-chatgpt-trading/tree/7e7beaeffc283f8b3f93e5bc888138cc217ea233).
- Priority: **P1 / intake-only**.
- Possible target: **ТрейдАгент** (outside pinned project-registry; HYPOTHESIS, not an assessment).
- Screened README, LICENSE and tree-level safety/reproducibility surfaces. The pinned tree contains a desk CLI, six skills, 13 strategy scripts and tests; Alpaca MCP is disabled by default but enabling it exposes trading toolsets, and the installer is partly unpinned.
- Next gate: offline source/test audit with frozen dependencies, explicit no-network/no-order assertion and artifact hashes; no install.sh, integration or broker calls are authorized.
