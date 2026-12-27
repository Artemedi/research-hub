# Ramulus — мультиагентная система длительного математического исследования

[Структурированная запись и связи](../catalog/studies/ramulus.md)

**Тип:** открытый инженерно-исследовательский проект и arXiv-статья. Ramulus не является доказательством общей надёжности агентных систем и не готовый production runtime.

**Первоисточники:** [статья arXiv:2612.41435](https://arxiv.org/abs/2612.41435), [репозиторий Ramulus](https://github.com/MoGuanlin/Ramulus), [README на commit 8f14e077](https://github.com/MoGuanlin/Ramulus/tree/8f14e077dc45392cd1d20ea3f7674a469717de46), [verification package](https://github.com/MoGuanlin/Ramulus/tree/8f14e077dc45392cd1d20ea3f7674a469717de46/delaunay-stretch-factor/verification).

**Маршрут:** **Сохранён в исследовательском портфеле как высокоприоритетный кандидат для offline evaluation** (`DOCUMENTED_CANDIDATE / NEEDS_INTEGRATION_EVIDENCE`). Главная ценность для нашей среды — persistent research state, tree of claims, независимые проверки, single-writer engine и возобновление долгой кампании. Это не рекомендация заменить DSH Runtime или запускать Ramulus на рабочих данных.

**AUTHOR_STATED:** Ramulus описывает исследование как дерево утверждений, которое поддерживает обычная программа. Новый агент получает состояние предыдущих ветвей, selector выбирает следующий маршрут, constructor формирует доказательство, checker пытается его опровергнуть, а engine применяет только валидные переходы. В статье заявлены два доказательства точного stretch factor планарных триангуляций Делоне `1.59349860184618…`, 73 и 137 agent tasks в двух proof campaigns, 21 и 42 checks, а также отдельный dense-retrieval case study.

**VERIFIED_LOCAL:** локально проверен commit `8f14e077dc45392cd1d20ea3f7674a469717de46`. Установлены `python-flint==0.8.0` и `sympy==1.12`; `verify_all.sh` завершился `All 14 programs passed`. Два PDF-доказательства присутствуют в репозитории и имеют 101 и 115 страниц. Офлайн smoke самого проекта прошёл через `compileall`, `qloop.sh --help/prompts/plan`, установку inner engine, `ramulus rules` и rendering bundled problem pack. Synthetic campaign lifecycle и tamper-canary также прошли. Полная агентная кампания не запускалась из-за несовместимого Codex CLI и ошибки child configuration. Это проверяет численные сертификаты и инженерные invariants, но не заменяет построчную независимую проверку математических доказательств.

**Потенциальный project fit:** `dsh-runtime` — кандидат на отдельный persistent research supervisor или источник design patterns для durable state machine; `dsh-team-context` — кандидат на claim/evidence handoff поверх существующей памяти; `agent-skills` — кандидат на bounded skill-evaluation campaigns с frozen evidence и independent checker. Для AKUZ возможна только будущая гипотеза по воспроизводимым DBA-исследованиям, без текущего integration seam.

**Ограничения:** это cooperative-agent fault isolation, а не adversarial sandbox. Полноценная безопасность зависит от OS sandbox. В конфигурации по умолчанию бюджеты `max_usd` и `max_tasks` равны `null`, child shell network включён, а API key используется дочерними процессами. Нужны container/VM, spend-limited key, `--max-usd`, ограничение сети и отдельный synthetic workspace. Нет доказанной пользы для DSH, agent-skills или AKUZ, нет независимого human mathematical audit и нет benchmark against our current supervisor.

**Минимальный следующий тест:** собрать небольшой synthetic campaign adapter для DSH без production writes. Сравнить baseline supervisor и Ramulus-style tree engine на 20–30 replayable tasks с искусственными claims, crash/resume, checker rejection, backtracking и tamper canary. Измерить lossless resume, invalid-transition rejection, evidence provenance, wall time, token cost и operator recovery time. Интеграцию в DSH Runtime отложить до измеримого выигрыша.

[Датированный инженерный обзор](../reviews/ramulus/2026-12-27.md) · [локальная проверка](../data/results/ramulus/2026-12-27-verification.json).
