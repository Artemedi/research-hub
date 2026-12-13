# Paper2Project — инструкция продолжения по 103 незакрытым исследованиям (2026-12-13)

Этот документ фиксирует точную точку остановки после полного прохода по всем 111 исследованиям ([сводка](../portfolio/2026-12-13/paper2project-hub-pass.md), [JSON](../data/results/research-portfolio/2026-12-13-paper2project-hub-pass.json), [скрипт оркестрации](../scripts/run_paper2project_hub.py)), чтобы следующая сессия/модель могла продолжить работу без повторного анализа с нуля.

## Текущий базис

- Рабочая ветка в `research-hub` и `project-registry`: `paper2project-hub-pass-20261213` (базовый `research-hub` `1fd1de9be0ead36cbdef61bbe55ade763331c9e2`, `project-registry` `633313a11820f335f6e7bbacfd0a2c8d19df3a6e`, `paper2project` `57991e6681ad683a5be8111b7d470fed5d53625b`).
- Локальное рабочее пространство `paper2project`: `$XDG_DATA_HOME/paper2project-hub-20261213` (в нём хранятся `checkpoints/*.json`, `state.sqlite3`, `references/`, `review-packets/`).
- **Уже не требуют повторного анализа на текущем снапшоте (8 шт.):**
  - `BENEFIT_CRITERIA_MET` (1): `kvset` (офлайн Podman `project_benefit` пройден; для `BENEFIT_DEMONSTRATED` нужны реальные, не синтетические трассы целевого стека).
  - `NOT_APPLICABLE` (7): `9ns`, `cera-moa`, `depthline`, `lemonsees`, `mobileprobe`, `random-attention`, `tufazip`.
- **Оставшийся фронт работ: 103 исследований** (`NEEDS_PROJECT_EVIDENCE`: 69, `ANALYSIS_ONLY`: 33, `ANALYSIS_REVIEW_REQUIRED`: 1).
  - Причина: у 109 из 111 исследований на момент прохода не было локального author checkout с офлайн-набором входов на диске, поэтому код автора не выдумывался; зафиксированы снапшоты, план, независимый эталон и блокер.

## Правила для следующей модели (обязательные)

1. **Не перетирать историю:** не изменять `studies/*.md`, `archive/dsh/`, `data/results/research-portfolio/2026-11-09-*` и существующие записи в `catalog/entities.json`. Новые проверки оформлять новыми датированными файлами `reviews/<id>/YYYY-MM-DD-<scope>.md` и `data/results/<id>/YYYY-MM-DD-<scope>.json` с `supersedes: null` на `Review`.
2. **Не выдумывать код автора:** в `paper2project` (`kind: reproduction` / `project_benefit`) запускается только оригинальный код автора на pinned `40-hex` SHA с записанной лицензией, либо явный benchmark/harness целевого проекта. Самописные прототипы и negative controls размещать в `experiments/<study_id>/` как `SYNTHETIC` (отдельно от авторского воспроизведения).
3. **Контейнерная изоляция:** все прогоны — только в rootless Podman с `--network=none`, `--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`. Независимый эталон и `expected` фиксировать **до** запуска контейнера.
4. **Граница публичного и приватного:** не переносить тексты `project-registry/projects/*/*/PROJECT.md`, секреты и абсолютные домашние пути в `research-hub`. Обратные ссылки в `project-registry` добавлять только в `## Связанные исследования (предварительный подбор)` и никогда для `NOT_APPLICABLE`.
5. **Валидация после правок:**
   ```sh
   node scripts/build-catalog.mjs
   node scripts/check.mjs
   node --test scripts/check.test.mjs scripts/entity-model.test.mjs scripts/document-assessment.test.mjs scripts/private-tmux.test.mjs
   git diff --check
   ```

---

## Бакет 1 — Снять замечания ревьюера (1 шт.)

Ревьюер вернул `revise` (`ANALYSIS_REVIEW_REQUIRED`). Начать с него:

- `cve-2026-82533-technical-disclosure` -> целевые проекты: HermesAgent, dsh-runtime; текущий обзор: [review](../reviews/cve-2026-82533-technical-disclosure/2026-12-13-paper2project.md); первоисточник: https://www.ox.security/blog/cve-2026-82533-deepseek-harness-ai-agent-sandbox-escape/.

## Бакет 2 — Есть публичный код / GitHub-ссылка (61 шт.)

**Как вести дальше:**
1. Выбрать приоритетные `study_id` под активные проекты (`dsh-runtime`, `Wiki_PG`, `agent-skills`, `agent-config`, `9router`, `dsh-paper2agent`, `HermesAgent`, `sequential-rca`).
2. Для выбранного `study_id` клонировать репозиторий автора во временный/кэш-каталог, зафиксировать `40-hex` SHA и лицензию, собрать локальный Podman-образ (с сетью на этапе сборки).
3. Зарегистрировать в `paper2project` `kind: reproduction` (офлайн, `--network=none`) для проверки заявлений автора (`REPRODUCED_BENEFIT_UNPROVEN`). При наличии готового `experiments/<id>/` проверить, является ли он синтетическим стендом проекта или обёрткой над кодом автора.
4. Если метод прошёл reproduction и есть реальный `integration seam` в нашем проекте, подготовить обезличенные/замороженные входные трассы проекта, приложить `reference` (`schema: 1`) до `job create` и прогнать `kind: project_benefit`.

| `study_id` | Статус 2026-12-13 | Целевые проекты | Локальный `experiments/` | Первоисточник |
| --- | --- | --- | --- | --- |
| `adaptive-prompt-injection-swarms` | `ANALYSIS_ONLY` | dsh-runtime, Harness, agent-skills | NO | https://arxiv.org/abs/2611.11861 |
| `agent-error-dataset` | `NEEDS_PROJECT_EVIDENCE` | Wiki_PG, dsh-paper2agent, akuz-issue | YES | https://arxiv.org/abs/2609.40111 |
| `alphaxiv-openresearch` | `ANALYSIS_ONLY` | dsh-paper2agent | YES | https://github.com/alphaXiv/OpenResearch |
| `anthropic-agent-automations` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, TelegramBot, wiki-tasks | YES | https://claude.dev/blog/building-effective-agent-automations/ |
| `auto-ontology` | `ANALYSIS_ONLY` | Wiki_PG, akuz-schema-inventory, akuz-optimizer-twin | YES | https://github.com/NVIDIA/auto-ontology |
| `avalanchebench` | `ANALYSIS_ONLY` | Wiki_PG, sequential-rca, AKUZ | NO | https://arxiv.org/abs/2605.24183 |
| `awesome-codex-subagents` | `NEEDS_PROJECT_EVIDENCE` | agent-skills, agent-config | NO | https://github.com/VoltAgent/awesome-codex-subagents |
| `benchshield` | `NEEDS_PROJECT_EVIDENCE` | dsh-paper2agent, agent-skills, dsh-runtime | YES | https://arxiv.org/abs/2609.11028 |
| `bigtext` | `NEEDS_PROJECT_EVIDENCE` | akuzlogparser, Wiki_PG | NO | https://github.com/erkinbek/bigtext |
| `chartli` | `NEEDS_PROJECT_EVIDENCE` | akuz-schema-inventory, akuzlogparser | YES | https://github.com/ahmadawais/chartli |
| `claude-swarm` | `NEEDS_PROJECT_EVIDENCE` | dsh-claude-primary-agent, dsh-runtime, wiki-tasks | NO | https://github.com/cj-vana/claude-swarm |
| `covert-assistance` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, agent-config, hermes-akuz-agents | YES | https://arxiv.org/abs/2609.39050 |
| `cursor-token-efficiency` | `ANALYSIS_ONLY` | HermesAgent, dsh-runtime | YES | https://cursor.com/blog/improved-token-efficiency |
| `daedalus` | `NEEDS_PROJECT_EVIDENCE` | agent-skills, dsh-team-context | YES | https://arxiv.org/abs/2610.08048 |
| `drag` | `NEEDS_PROJECT_EVIDENCE` | Wiki_PG, dsh-team-context, sequential-rca | YES | https://arxiv.org/abs/2609.17709 |
| `drift-inspector` | `NEEDS_PROJECT_EVIDENCE` | dsh-paper2agent, Wiki_PG | YES | https://aclanthology.org/2026.emnlp-demos.13/ |
| `dsh-superagent-prototype` | `NEEDS_PROJECT_EVIDENCE` | Wiki_PG, dsh-paper2agent, dsh-claude-primary-agent | YES | https://github.com/deepseek-ai/dsh-superagent-prototype |
| `exactly-once-limbo` | `ANALYSIS_ONLY` | HermesAgent, TelegramBot | YES | https://arxiv.org/abs/2609.29095 |
| `freehand` | `NEEDS_PROJECT_EVIDENCE` | agent-config, agent-skills, dsh-runtime | NO | https://arxiv.org/abs/2612.02442v1 |
| `github-actions-log-secret-scanning` | `NEEDS_PROJECT_EVIDENCE` | agent-config, dsh-paper2agent, TelegramBot | NO | https://github.blog/changelog/2026-11-09-secret-scanning-detects-secrets-in-github-actions-workflow-logs/ |
| `google-skills` | `NEEDS_PROJECT_EVIDENCE` | agent-skills, akuz-issue | NO | https://github.com/google/skills |
| `gshell` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, agent-skills, dsh-runtime | YES | https://github.com/Spectra010s/gshell |
| `harness2` | `ANALYSIS_ONLY` | agent-config, dsh-runtime | YES | https://arxiv.org/abs/2610.14224 |
| `hyperresearch` | `NEEDS_PROJECT_EVIDENCE` | dsh-paper2agent, agent-skills | YES | https://github.com/jordan-gibbs/hyperresearch/tree/aece65f9307197119629beacf8aeaf8cc80e999a |
| `inspektor-gadget` | `ANALYSIS_ONLY` | Wiki_PG, AKUZ, sequential-rca | YES | https://github.com/inspektor-gadget/inspektor-gadget |
| `jetstream` | `NEEDS_PROJECT_EVIDENCE` | akuz-optimizer-twin | YES | https://arxiv.org/abs/2610.20527 |
| `karpathy-autoresearch` | `NEEDS_PROJECT_EVIDENCE` | dsh-paper2agent, Wiki_PG, agent-skills | YES | https://github.com/karpathy/autoresearch/tree/228791fb499afffb54b46200aca536f79142f117 |
| `kvtether` | `NEEDS_PROJECT_EVIDENCE` | dsh-runtime, HermesAgent, Wiki_PG | YES | https://arxiv.org/abs/2609.39819 |
| `local-knowledge-graph` | `NEEDS_PROJECT_EVIDENCE` | sequential-rca | YES | https://github.com/punnerud/Local_Knowledge_Graph/tree/58fce402c7d15a3f5abcc8d0b1e920c1be5071b5 |
| `maadbench` | `ANALYSIS_ONLY` | agent-skills, dsh-runtime, hermes-akuz-agents | YES | https://arxiv.org/abs/2609.36556 |
| `mcp-toolbox-postgres` | `ANALYSIS_ONLY` | Wiki_PG | YES | https://github.com/googleapis/mcp-toolbox |
| `microsoft-skill-recorder` | `NEEDS_PROJECT_EVIDENCE` | agent-config, agent-skills, dsh-team-context | NO | https://github.com/microsoft/skill-recorder/tree/505c97ae47be5642c0e1b44ebb8d1c1530c298fa |
| `novafabric` | `ANALYSIS_ONLY` | dsh-runtime, hermes-akuz-agents, sequential-rca | NO | https://arxiv.org/abs/2609.12582 |
| `open-steps` | `NEEDS_PROJECT_EVIDENCE` | agent-config, agent-skills, dsh-team-context | NO | https://github.com/kharmanskyi/open-steps |
| `paper2agent` | `NEEDS_PROJECT_EVIDENCE` | dsh-paper2agent, paper2agent-index | YES | https://www.nature.com/articles/s41586-026-11044-y |
| `pgbot` | `ANALYSIS_ONLY` | Wiki_PG, hermes-akuz-agents, sequential-rca | YES | https://github.com/pgrundev/pgbot/tree/826531fefd7d13b4381327acd4cce5be98bd71eb |
| `rea` | `NEEDS_PROJECT_EVIDENCE` | developer-safe-dotnet-core, psqlqa, MyPartyIsGrinding | NO | https://github.com/morluto/rea |
| `realm` | `ANALYSIS_ONLY` | Wiki_PG, dsh-team-context | YES | https://arxiv.org/abs/2609.16053 |
| `recap` | `ANALYSIS_ONLY` | Wiki_PG, dsh-runtime, dsh-team-context | YES | https://arxiv.org/abs/2609.40118 |
| `red-teaming-auto-mode` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, agent-config, dsh-runtime | NO | https://arxiv.org/abs/2609.19587 |
| `rrsi` | `ANALYSIS_ONLY` | agent-config, dsh-runtime | YES | https://arxiv.org/abs/2609.24972 |
| `self-replicating-prompt-injections` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, agent-config, dsh-team-context | NO | https://alignment.openai.com/misalignment-reports/self-replicating-prompt-injections-exist |
| `sentinel-x` | `NEEDS_PROJECT_EVIDENCE` | sequential-rca, dsh-runtime | NO | https://github.com/peloyl/SENTINEL-X |
| `sequential-diagnosis-language-models` | `ANALYSIS_ONLY` | sequential-rca, TrinMedicalBot | NO | https://doi.org/10.1126/science.aeh7930 |
| `simurg` | `NEEDS_PROJECT_EVIDENCE` | 9router, dsh-runtime | YES | https://github.com/doofzoff/SIMURG/blob/2831a92359cdaf1b38cc14f55e74251e09a91e0b/paper/simurg_paper.pdf |
| `skilldeck` | `NEEDS_PROJECT_EVIDENCE` | agent-skills, agent-config | NO | https://github.com/crossoverJie/SkillDeck |
| `socktop` | `NEEDS_PROJECT_EVIDENCE` | Wiki_PG, akuz-schema-inventory, HermesAgent | NO | https://github.com/jasonwitty/socktop |
| `spillway` | `NEEDS_PROJECT_EVIDENCE` | dsh-runtime | NO | https://arxiv.org/abs/2611.07222 |
| `statecomp` | `NEEDS_PROJECT_EVIDENCE` | dsh-runtime, dsh-team-context | NO | https://arxiv.org/abs/2609.27298 |
| `tencent-teamai-cli` | `ANALYSIS_ONLY` | agent-skills, dsh-team-context, teamai-cli | NO | https://github.com/Tencent/teamai-cli |
| `toolgrad` | `NEEDS_PROJECT_EVIDENCE` | dsh-paper2agent, agent-skills, dsh-runtime | YES | https://aclanthology.org/2026.findings-acl.950/ |
| `understand-anything` | `NEEDS_PROJECT_EVIDENCE` | Harness, MyWiki, akuz-schema-inventory | YES | https://github.com/Egonex-AI/Understand-Anything/tree/4e6d3299017a7432da15957874992837a315c5b4 |
| `unreal-agent` | `ANALYSIS_ONLY` | HermesAgent, agent-config, dsh-runtime | NO | https://www.youtube.com/watch?v=eFBSlgXG3U0 |
| `unsloth-decision-model` | `NEEDS_PROJECT_EVIDENCE` | 9router, dsh-runtime | NO | https://unsloth.ai/docs/basics/train-your-own-decision-model-with-unsloth |
| `vaultui` | `NEEDS_PROJECT_EVIDENCE` | agent-config, Harness | NO | https://github.com/miladbeigi/vaultui |
| `vercel-agent-desktop` | `NEEDS_PROJECT_EVIDENCE` | agent-config, agent-skills, concept-loom-desktop | YES | https://github.com/vercel-labs/agent-desktop |
| `veriharness` | `NEEDS_PROJECT_EVIDENCE` | dsh-paper2agent, agent-skills, developer-safe-dotnet-core | YES | https://arxiv.org/abs/2610.00972 |
| `warp-skill-doctor` | `NEEDS_PROJECT_EVIDENCE` | agent-config, agent-skills, dsh-team-context | NO | https://www.warp.dev/skill-doctor |
| `yahont-ce` | `NEEDS_PROJECT_EVIDENCE` | Wiki_PG, MyWiki, dsh-team-context | YES | https://github.com/pipedude/yahont-ce/tree/367b48da9de2d296f905aca4bf0eb384043bf643 |
| `youtube-skills` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, TelegramBot, agent-skills | YES | https://github.com/ZeroPointRepo/youtube-skills/tree/4f7994b94e7d5e250c3b51102d609992e04d5d0d |
| `zero-code` | `NEEDS_PROJECT_EVIDENCE` | agent-config, dsh-runtime, wiki-tasks | YES | https://github.com/0-SOFT/0-CODE/tree/47f6a81724e87ff5e916f0eb146516d801a8fb28 |

## Бакет 3 — Статья или blog без GitHub-кода (41 шт.)

**Как вести дальше:**
1. Не пытаться запускать `paper2project` `reproduction` без авторского кода.
2. Проверять переносимые идеи одним из двух путей:
   - **Узкий синтетический / negative-control стенд** в `experiments/<study_id>/` (если стоит `Локальный experiments/: YES` — сначала переиспользовать и уточнить существующий скрипт и оракул).
   - **Парный офлайн A/B на коде целевого проекта** (`kind: project_benefit` с pinned SHA нашего репозитория `dsh-runtime` / `Wiki_PG` / `9router` / `agent-skills`, где Baseline = текущий код проекта, Candidate = патч/конфиг по методике статьи, а вход = замороженные трассы/фикстуры и независимый оракул).
3. Если в целевом проекте отсутствует сам контур/нагрузка или стоимость внедрения не оправдана — перевести оценку в `DEFERRED` или `NOT_APPLICABLE` в новом датированном обзоре.

| `study_id` | Статус 2026-12-13 | Целевые проекты | Локальный `experiments/` | Первоисточник |
| --- | --- | --- | --- | --- |
| `agent-mosaic` | `NEEDS_PROJECT_EVIDENCE` | Wiki_PG, TrinMedicalBot, dsh-runtime | YES | https://arxiv.org/abs/2610.30418 |
| `agent-risk` | `ANALYSIS_ONLY` | agent-config, dsh-runtime, HermesAgent | YES | https://arxiv.org/abs/2610.16280 |
| `agent-transfer-protocol` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, hermes-akuz-agents | YES | https://arxiv.org/abs/2610.38398 |
| `agentic-self-awareness` | `ANALYSIS_ONLY` | agent-skills, hermes-akuz-agents, sequential-rca | YES | https://arxiv.org/abs/2610.19226 |
| `anthropic-unhobbling` | `NEEDS_PROJECT_EVIDENCE` | agent-config, agent-skills, dsh-runtime | NO | https://claude.dev/blog/unhobbling-agent-harnesses/ |
| `behavior-beyond-text` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, agent-config, dsh-runtime | YES | https://arxiv.org/abs/2610.28982 |
| `bird-rl` | `NEEDS_PROJECT_EVIDENCE` | akuz-schema-inventory, dsh-runtime, sequential-rca | YES | https://arxiv.org/abs/2610.29426 |
| `concordat` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, developer-safe-dotnet-core, dsh-runtime | YES | https://arxiv.org/abs/2610.37461 |
| `database-agent-observability` | `NEEDS_PROJECT_EVIDENCE` | Wiki_PG, sequential-rca | YES | https://arxiv.org/abs/2611.17304 |
| `decision-geometry-harness` | `ANALYSIS_ONLY` | HermesAgent, agent-config, dsh-runtime | YES | https://arxiv.org/abs/2610.37255 |
| `dsh-creator-mode` | `NEEDS_PROJECT_EVIDENCE` | agent-skills, dsh-runtime | YES | https://cdn.deepseek.com/harness/dsh-creator-mode-prompt-collection-en.html |
| `experienceindex` | `ANALYSIS_ONLY` | Wiki_PG, dsh-team-context, paper2agent-index | YES | https://arxiv.org/abs/2610.10091 |
| `geoagent` | `ANALYSIS_ONLY` | dsh-paper2agent, akuz-schema-inventory, developer-safe-dotnet-core | YES | https://arxiv.org/abs/2610.31096 |
| `goal-aware-dynamic-collaboration` | `NEEDS_PROJECT_EVIDENCE` | agent-skills, dsh-runtime, hermes-akuz-agents | YES | https://arxiv.org/abs/2610.39193 |
| `google-antigravity` | `NEEDS_PROJECT_EVIDENCE` | dsh-runtime | YES | https://antigravity.google/docs/cli/headless/ |
| `gpt6-astra-skills-prompts` | `ANALYSIS_ONLY` | agent-config, agent-skills, dsh-runtime | NO | https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra |
| `harnesssecurity-bench` | `ANALYSIS_ONLY` | HermesAgent, dsh-runtime | YES | https://arxiv.org/abs/2610.07639 |
| `htn-orchestrate` | `NEEDS_PROJECT_EVIDENCE` | dsh-runtime, hermes-akuz-agents | YES | https://arxiv.org/abs/2610.22195 |
| `hyra-2` | `ANALYSIS_ONLY` | dsh-paper2agent, Harness, HermesAgent | YES | https://hy.tencent.com/research/hyra2 |
| `ipfire-fireperf` | `ANALYSIS_ONLY` | AKUZ, sequential-rca | YES | https://www.ipfire.org/fireperf |
| `jevagentharness` | `ANALYSIS_ONLY` | dsh-runtime | YES | https://arxiv.org/abs/2610.21412 |
| `julia-1` | `NEEDS_PROJECT_EVIDENCE` | 9router, dsh-runtime | YES | https://supersoniclabs.ai/julia-1/ |
| `lago` | `ANALYSIS_ONLY` | agent-skills, dsh-runtime, hermes-akuz-agents | YES | https://arxiv.org/abs/2610.19843 |
| `matoi` | `ANALYSIS_ONLY` | HermesAgent, developer-safe-dotnet-core, dsh-runtime | YES | https://arxiv.org/abs/2610.21394 |
| `memcomposer` | `ANALYSIS_ONLY` | dsh-runtime, dsh-team-context | YES | https://arxiv.org/abs/2610.21091 |
| `memory-centric-continual-learning` | `NEEDS_PROJECT_EVIDENCE` | Wiki_PG, agent-skills, dsh-team-context | YES | https://arxiv.org/abs/2610.29357 |
| `memscope` | `NEEDS_PROJECT_EVIDENCE` | agent-skills, dsh-team-context | NO | https://arxiv.org/abs/2610.21170 |
| `package-hallucination-rule-files` | `NEEDS_PROJECT_EVIDENCE` | agent-config, agent-skills, developer-safe-dotnet-core | NO | https://arxiv.org/abs/2610.09264 |
| `poisoned-skills` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, agent-config, agent-skills | NO | https://arxiv.org/abs/2610.37738 |
| `polar` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, dsh-runtime | NO | https://arxiv.org/abs/2610.08082 |
| `postgresql-19-ga-2026` | `ANALYSIS_ONLY` | Wiki_PG, developer-safe-dotnet-core | YES | https://www.postgresql.org/docs/19/release-19.html |
| `postgresql-2026-11-minor-releases` | `NEEDS_PROJECT_EVIDENCE` | Wiki_PG, developer-safe-dotnet-core | YES | https://www.postgresql.org/docs/release/18.7/ |
| `rea-bench` | `NEEDS_PROJECT_EVIDENCE` | dsh-runtime | NO | https://arxiv.org/abs/2611.16493 |
| `remory` | `NEEDS_PROJECT_EVIDENCE` | bitvec-dsh | NO | https://arxiv.org/abs/2610.11287 |
| `reva` | `NEEDS_PROJECT_EVIDENCE` | Wiki_PG, dsh-team-context | YES | https://arxiv.org/abs/2609.11209 |
| `silent-cue-loss` | `NEEDS_PROJECT_EVIDENCE` | dsh-paper2agent, Wiki_PG | YES | https://arxiv.org/abs/2610.30026 |
| `squidagent` | `NEEDS_PROJECT_EVIDENCE` | dsh-runtime, hermes-akuz-agents | NO | https://arxiv.org/abs/2610.08647 |
| `static-library-hallucinations` | `ANALYSIS_ONLY` | dsh-paper2agent | YES | https://arxiv.org/abs/2604.07755 |
| `swrouter` | `NEEDS_PROJECT_EVIDENCE` | 9router, HermesAgent, dsh-runtime | NO | https://arxiv.org/abs/2609.11414 |
| `transferable-tool-selection` | `NEEDS_PROJECT_EVIDENCE` | HermesAgent, akuz-schema-inventory, dsh-runtime | NO | https://arxiv.org/abs/2610.31483 |
| `trust-region-injection` | `NEEDS_PROJECT_EVIDENCE` | agent-config, agent-skills, dsh-runtime | NO | https://arxiv.org/abs/2610.38867 |
