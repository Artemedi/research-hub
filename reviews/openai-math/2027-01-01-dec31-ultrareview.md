# OpenAI Math — аудит релиза 31.12.2026, Lean Comparator и границ доверия

**Дата:** 2027-01-01. **Тип:** независимый read-only аудит (`PARTIAL_SOURCE_REVIEW`, локальный прогон Lean `NOT_RUN`).  
**Карточка:** [openai-math](../../studies/openai-math.md) · **Исторический снимок:** [2026-10-07-math-models-assessment](../../archive/dsh/knowledge/research/2026-10-07-math-models-assessment.md)  
**Первоисточник:** `https://github.com/openai/math` @ `a2bbc6fd79ca59f967fa6599169d1e688ca75185` (`2026-12-31T22:34:17Z`, PR #12 `openai/codex/update-12-31`, лицензия `Apache-2.0`).

## 1. Эволюция корпуса: 07.10.2026 vs 31.12.2026

| Метрика | Снимок 07.10.2026 (архив DSH) | Релиз 31.12.2026 (`a2bbc6fd`) | Комментарий |
| --- | ---: | ---: | --- |
| Семейств в `CONTENTS.md` | 372 | **386** | ID `1..391`, отсутствуют `45, 61, 70, 123, 163` |
| Манускриптов (PDF) | 722 | **821** | `+ 1` `guide/guide.pdf` = `822` уник. ссылки (`823` вхождения из-за дубля `Vacuum-gravitational-collapse-I`) |
| Оценка Lean в `README.md` | `~42%` (`300 / 719`) | `~42%` *(устарела)* | `README.md` не обновлён под декабрьскую волну |
| Пересечение `formalization.yaml` ↔ `CONTENTS.md` | 235 / 372 семейств | **238 / 821 (28.99%)** PDF | `240` `sources` (`2` вне текущего `CONTENTS.md`), `371` `main_results`, `278` уник. `comparator_config` |
| Выпуск 31.12.2026 (55 статей) | — | **27 / 55 (49.1%)** | `31 / 31` уник. `ComparatorChallenges/*.json` в `main_results` |
| Статус ревью в `formalization.yaml` | без внешнего ревью | `review.status: "unchecked"` | `automation.methods: [{method: agent}]` |

Локально в снимке `2026-10-07` были прогнаны `14 / 405` постановок `Comparator` (`14 PASS`, `0 FAIL`, 8 ГБ cgroup, 10–27 мин/задача). В данном аудите `2027-01-01` сборка и запуск `lake build` / `comparator` / `nanoda` / `con-leche` имеют статус **`NOT_RUN`**.

## 2. Разбор семейств 388–391 и 158

| Family | Тема (дата) | В `formalization.yaml` | Объём / ключевая особенность постановки |
| --- | --- | ---: | --- |
| **388** | *Robust blowup in unforced 3D Navier–Stokes* (28.12.2026) | **5 / 5 (100%)** | `7` уник. конфигов (`12` строк). В Paper IV (`th:main`, `cor:kato`) заявлено отрицание Statement (A) Феффермана при нулевой силе (`f := 0`, `InitialVelocityConditionDecay`). В отличие от сентябрьской `Family 376` (`f != 0`, универсальное вычисление без blowup). |
| **389** | *The arithmetic tensor curve* (30.12.2026) | **11 / 39 (28.2%)** | **`3 953 / 19 125` стр. (20.7%)**; **`28 / 39` томов (`15 172` стр., `79.3%`) без Lean** (все `10` литерных + `IX, X, XIV–XXIX`). Постановка `GrandRiemannHypothesis.lean` (`328` L, `enable_nanoda: true`, коммит `c2ab1aacf395`) — отдельная от более ранней `QuasiRiemannHypothesis.lean` (`7/8 < s.re`, `enable_nanoda: false`). |
| **390** | *Failure of weak and strong cosmic censorship* (30.12.2026) | **6 / 6 (100%)** | `7` уник. конфигов (`8` строк). Гладкие вакуумные начальные данные (`eq:launch-wide`), голая сингулярность и горизонт Коши. В одном `CosmicCensorship.lean` (`737` L) фиксируются `SmoothExtension`/`FiniteArrival`/`Singular`/`Seen`, но не мощность `2^{ℵ_0}` неэквивалентных продолжений (отдельные файлы в `lean/docs/390.md`). |
| **391** | *Newtonian explosions, computation and the semiclassical limit* (29.12.2026) | **5 / 5 (100%)** | `6` уник. конфигов (`8` строк). Опровержение гипотезы Саймона при `N >= 6` (4 интервально-арифметические проверки в Paper II), вероятность выживания = `Ω_U^R` Чайтина (`padicValNat 2`), расходимость энтропии запутанности при `ℏ -> 0` (`sixBodyEntanglement`). |
| **158** | *Hadwiger–Nelson problem `χ(ℝ²) = 7`* (09.12.2026) | `PlaneColoring.lean` | Создан `2026-10-06` (`adc7f1241b42`), обновлён `2026-12-31` (`c2ab1aacf395`, `Erdos508.lean`). **Не** один конечный граф: верхняя оценка — решётка Исбелла (`Seven.lean`), нижняя — теорема переноса (`Cover.not_hasLaw`) + `.xz` конечные сертификаты (Python + Rust), проверка через `con-leche --verified --olean --compare` (`GLIBC_TUNABLES=glibc.malloc.mmap_max=0`, `enable_nanoda: false`). |

Во всех `16` статьях семейств `388`, `390`, `391` присутствуют полные исходники `build/main.tex` (не `PDF_ONLY`). Математическая корректность многосотстраничных доказательств в рамках обзора не проверялась (`NOT_RUN`).

## 3. Защита от spec-gaming и таксономия `withdrawn` / `revised`

- **Инструментарий:** `leanprover/lean4:v4.34.1`, `leanprover/comparator`, `landrun`, `lean4export`, `nanoda`.
- **`enable_nanoda`:** `true` в **`9 / 13`** проверенных конфигов (`GRH`, `GRC`, `GLG`, `LF`, `BK`, `FM`, `CC`, `NHP`, `NE`) и `false` в **`4 / 13`** (`PlaneColoring`, `QuasiRiemannHypothesis`, `NavierStokesStableBlowup`, `ExtendedRiemannHypothesis`).
- **`lean/patches/`:** `27` файлов `*-lean4341.patch` + `README.md` — только патчи совместимости сторонних пакетов в `.lake/packages/` под Lean 4.34.1; патчей ядра Lean нет.
- **Скан 16 Lean-файлов (`13` solution + `OAI.lean` + `Main.lean` + `Erdos508.lean`):** **0** кодовых вхождений `sorry`, `admit`, `axiom`, `unsafe`, `implemented_by`, `extern`, `native_decide`, `trustCompiler`, `Lean.ofReduceBool`, `opaque`, `partial` (`unsafe env.evalConstCheck` в `lean/lakefile.lean:662` — только конфигурация Lake). Транзитивные `52 021` файл в `lean/OAI/` исчерпывающе не проверялись.
- **Главный остаточный риск:** во всех `13` проверенных конфигах `definition_names: []`, разрешены только `[propext, Quot.sound, Classical.choice]`, однако тяжёлые постановки вводят кастомные структуры прямо в challenge-файле. Автоматический `PASS` не доказывает эквивалентность этих структур классическим теоремам.

**Реестр сбоев ИИ (`history.md`):**

| Класс ошибки | Примеры | Последствие |
| --- | --- | --- |
| Ошибка знака / ориентации | `Algebraicity-of-Weil-classes-on-split-abelian-eightfolds` (06.10.2026) | `WITHDRAWN`: неверный знак `+1` вместо `-1` для обратного следа стабилизации |
| Каскадный сбой зависимости | `Kuga-Satake-Correspondences`, `rational-Hodge-conjecture-for-products-of-K3` (06.10.2026) | **`2` дополнительных `WITHDRAWN`** из-за переиспользования сломанной конструкции |
| Завышенная оценка / неточный квантор | `Tate-Shafarevich` Prop 18.3 (25.12.2026), *Taming implies compatibility* (06–07.10.2026) | `CORRECTION` / `REVISED` (всего `14` исправленных работ в волне 06–07.10.2026: равенство конусов, пробелы сходимости, неявные гипотезы) |
| Устаревшая перекрёстная ссылка | `13` обновлений ссылок (07.10.2026), `lean/docs/376.md` → старая папка | Рассинхрон документации и навигации |

## 4. Применимость к портфелю

| Исследование | Целевой проект | Причина соответствия по профилю | Ограничения | Следующий минимальный тест | Статус доказательности |
| --- | --- | --- | --- | --- | --- |
| OpenAI Math (`ComparatorChallenges`, `withdrawn` log) | [akuz-optimizer-twin](../../projects/akuz-optimizer-twin.md) | Разделение генератора и замороженного оракула, сертификатная раскраска графов конфликтности и явный `UNKNOWN` для неразрешимого остатка в планировании проверок | Прямого гомоморфизма чистой математики на SQL/UI нет; локальные Lean-проверки `NOT_RUN` | Офлайн A/B: жадное планирование vs детерминированная раскраска с сертификатом отсутствия конфликтов, явный `UNKNOWN` для непокрытого остатка | `DOCUMENTED_CANDIDATE / NEEDS_EVIDENCE` |
| OpenAI Math (`ComparatorChallenges`, `definition_names`, `withdrawn`) | [agent-skills](../../projects/agent-skills.md) | Перенос правил `spec_origin` (`stdlib`/`canonical`/`custom`), вектора `A10` (дрейф спецификации оракула) и запрета экстраполяции частичной верификации в `ultrareview`, `circumlab`, `research-intake` | Требуется слепая проверка, что новые правила не размывают существующий контракт скиллов | Автоматические контрактные тесты frontmatter/правил и ретроспективный тест на кейсах ослабленной спецификации | `DOCUMENTED_CANDIDATE / NEEDS_EVIDENCE` |
| OpenAI Math (`Family 389` башня, `withdrawn` каскад) | [dsh-paper2agent](../../projects/dsh-paper2agent.md) | Раздельный учёт верифицированного ядра и длинных неформализованных цепочек зависимостей, content-addressed переиспользование проверенных артефактов | Математическая верификация вне контура контейнеров; локальная компиляция Lean `NOT_RUN` | Офлайн-проверка Stage 2 досье на многошаговой связке препринтов: пометка вершины `NEEDS_EVIDENCE` при пробеле в базовой лемме | `DOCUMENTED_CANDIDATE / NEEDS_EVIDENCE` |
| OpenAI Math (теоремы Навье–Стокса, ОТО, `ζ(s)`, 6 тел) | [AKUZ](../../projects/AKUZ.md) | Предметные теоремы не относятся к OLTP SQL, бизнес-правилам и релизным проверкам прикладной системы | Нет прямого предметного контракта и измеримой метрики полезности | Не требуется до появления прямой прикладной задачи | `NO_DIRECT_FIT` |

**Оценка ценности / сложности (1–10):**
- Инженерные практики (`Comparator` + `spec_origin` + `withdrawn`-реестр + учёт частичного покрытия): **ценность `8/10`, сложность `3/10`** (переносятся без Lean, через контракты скиллов и лёгкие чекеры).
- Воспроизведение самих Lean-доказательств (`Family 388–391`): **ценность `2/10`, сложность `9/10`** (тяжёлый compute, риск самописных определений, отсутствие практического гомоморфизма на портфель).

## 5. Дизайн минимальных офлайн A/B-тестов

1. **Контроль `spec_origin` (`stdlib`/`canonical`/`custom`) и `A10`:** на синтетическом наборе пар «честная постановка vs ослабленная самописная постановка» измерить долю выявленных расхождений без ложных `PASS` (контроль: 0 изменений исходников проверяемых систем).
2. **Расчёт частичного покрытия составных релизов:** на кейсе `openai/math` (`238/821 = 28.99%` в целом, `27/55 = 49.1%` для волны 31.12, `11/39` для `Family 389`) проверить, что пайплайн не присваивает `INDEPENDENTLY_VERIFIED` неформализованной части.
3. **Каскадная инвалидация при `WITHDRAWN`:** при пометке корневой леммы/артефакта статусом `WITHDRAWN` зависимые записи должны автоматически понижаться до `NEEDS_EVIDENCE`/`STALE` без удаления истории.

## 6. Решение

- **Корпус `openai/math` в целом:** **Рассмотрен и отложен** (`REVIEWED_DEFERRED` — `AUTHOR_REPORTED` / `NEEDS_EVIDENCE`, внешнее peer review отсутствует, Lean-прогон `NOT_RUN`).
- **Инженерный слой (`ComparatorChallenges`, `lean/patches`, журнал `withdrawn`):** `DOCUMENTED_CANDIDATE / NEEDS_EVIDENCE` для `akuz-optimizer-twin`, `agent-skills`, `dsh-paper2agent` (`REGISTRY_BACKLINKS_PENDING`).
