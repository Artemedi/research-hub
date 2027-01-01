# OpenAI Math — корпус математических препринтов ИИ и формальная верификация в Lean 4

[Структурированная запись и связи](../catalog/studies/openai-math.md)

## Источник

- **Репозиторий:** [github.com/openai/math](https://github.com/openai/math)
- **Закреплённая ревизия (HEAD):** `a2bbc6fd79ca59f967fa6599169d1e688ca75185` (`2026-12-31T22:34:17Z`, PR #12 `openai/codex/update-12-31`)
- **Лицензия:** `Apache-2.0`
- **Тип источника:** открытый корпус AI-сгенерированных математических препринтов и машинально-проверяемой инфраструктуры на Lean 4 (без внешнего peer review).

## Состав и проверяемые артефакты

- **Каталог `CONTENTS.md`:** **386** семейств (нумерация `1..391`, пропущены `45, 61, 70, 123, 163`), **821** уникальный PDF манускрипт (`+ 1` `guide/guide.pdf` = `822` уникальных PDF-ссылки; `823` всего из-за повторного упоминания `Vacuum-gravitational-collapse-I`). В `preprints/` насчитывается `814` папок верхнего уровня (`783` активные + `31` архивная, включая `3` отозванные работы и `27` парных старых версий от `06–07.10.2026`).
- **Формальный охват `lean/formalization.yaml` (`v0.4`, `132 135` байт):** `240` записей `sources`; точное пересечение с `CONTENTS.md` составляет **`238 / 821 = 28.99%`** манускриптов (при устаревшей оценке `~42%` в `README.md`, сохранившейся от снимка `07.10.2026`: `300 / 719`). В `status.main_results` указана `371` декларация (`349` с `comparator_config`, `22` без, `278` уникальных JSON).
- **Выпуск `31.12.2026` (`55` манускриптов + `guide.pdf`):** **`27 / 55 = 49.1%`** присутствуют в `lean/formalization.yaml` (`31 / 31` уникальный `ComparatorChallenges/*.json`): `Family 388` (`5/5`, Navier–Stokes `f = 0`), `Family 389` (`11/39`, `3 953 / 19 125` стр., *The arithmetic tensor curve*), `Family 390` (`6/6`, *Vacuum cosmic censorship*), `Family 391` (`5/5`, *Newtonian explosions, computation and the semiclassical limit*).
- **Инфраструктура верификации:** `leanprover/lean4:v4.34.1`, `leanprover/comparator`, песочница `landrun`, `lean4export`, независимый чекер `nanoda`, а для `PlaneColoring` (`Family 158`, `χ(ℝ²) = 7`) — `con-leche --verified --olean --compare`.

## Доказательность и ограничения

- В `lean/formalization.yaml` выставлен `review.status: "unchecked"` (`automation.methods: [{method: agent}]`).
- Во всех `13` проверенных `ComparatorChallenges/*.json` задано `definition_names: []`; разрешены только стандартные аксиомы `propext`, `Quot.sound`, `Classical.choice`. Главный риск — **семантический сдвиг кастомных определений**, заданных внутри самого challenge-файла (например, `GrandRiemannHypothesis.lean` 328 строк, `BlochKato.lean` 662 строки, `CosmicCensorship.lean` 737 строк), а не наличие `sorry`.
- В `Family 389` **28 / 39 (71.8%)** томов (`15 172 / 19 125` стр., `79.3%`) находятся вне `formalization.yaml`. Риск ошибок в длинных неформализованных ИИ-цепочках мультипликативно растёт с глубиной башни зависимостей.
- Зафиксированы **`3 WITHDRAWN`** работы от `06.10.2026` (объявлены `07.10.2026` в `history.md`), вызванные одной каскадной ошибкой знака/ориентации в stabilization-trace конструкции.
- Локальная компиляция и прогон `lake build` / `comparator` / `nanoda` / `con-leche` в рамках данного обзора имеют статус **`NOT_RUN`**; транзитивные `52 021` файл в `lean/OAI/` исчерпывающе не сканировались.

## Применимость к портфелю

- **Переносимые инженерные практики (`DOCUMENTED_CANDIDATE / NEEDS_EVIDENCE`):** паттерн замороженного `Comparator` вне зоны записи генератора + контроль `spec_origin` (`stdlib` | `canonical` | `custom`), раздельный учёт проверенного ядра и неформализованных зависимостей, публичный реестр `withdrawn` с причиной сбоя ИИ и сертификация графовых разбиений/артефактов применимы к [`akuz-optimizer-twin`](../projects/akuz-optimizer-twin.md), [`agent-skills`](../projects/agent-skills.md) и [`dsh-paper2agent`](../projects/dsh-paper2agent.md).
- **Предметная математика и физика (`NO_DIRECT_FIT`):** сами теоремы о `ζ(s)`, Навье–Стоксе, вакуумной ОТО и задаче 6 тел не имеют гомоморфизма на OLTP SQL, бизнес-логику и инфраструктуру [`AKUZ`](../projects/AKUZ.md).

## Решение

- **Корпус целиком (включая выпуск `31.12.2026` и неформализованные тома `Family 389`):** **Рассмотрен и отложен** (`REVIEWED_DEFERRED` — `AUTHOR_REPORTED` / `NEEDS_EVIDENCE`, внешнее peer review отсутствует, локальный прогон Lean `NOT_RUN`).
- **Инженерный слой (`ComparatorChallenges`, `lean/patches`, журнал `withdrawn`):** кандидат для дальнейшего использования в портфеле (`DOCUMENTED_CANDIDATE / NEEDS_EVIDENCE`; обратные ссылки в приватном `project-registry` не обновлялись — `REGISTRY_BACKLINKS_PENDING`).
- Подробности: [Независимый аудит релиза 31.12.2026](../reviews/openai-math/2027-01-01-dec31-ultrareview.md) · [Портфельная сводка периода](../portfolio/2027-01-01/review.md) · [Архивная оценка снимка от 07.10.2026](../archive/dsh/knowledge/research/2026-10-07-math-models-assessment.md).
