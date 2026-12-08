# Freehand: The Bitter Lesson Comes to Agent Harnesses

[Структурированная запись и связи](../catalog/studies/freehand.md)

**Источник:** Zeng et al., Microsoft Research и университеты-партнёры. [arXiv:2612.02442v1](https://arxiv.org/abs/2612.02442v1), 2026-12-01; [полный HTML](https://arxiv.org/html/2612.02442v1); [авторский код](https://github.com/microsoft/FreeHand); [страница исследования](https://microsoft.github.io/FreeHand/). Научный препринт, peer review не установлен. Дата поступления: 2026-12-09.

**Метод:** минимизация предписывающего агентного runtime; одна общая shell-операция, самостоятельное управление рабочим контекстом, ресурсная телеметрия. Внешние разрешения и общие лимиты не относятся к удаляемым поведенческим подсказкам.

**Результаты авторов:** в 11 конфигурациях frontier-моделей средний score выше first-party harness; макроэффект +5,1 п.п., снижение агрегированной средней стоимости 49,2%. Для GPT-6 Sol, Claude Sonnet 5.5 и DeepSeek V4.1 Flash на Terminal-Bench 4 направление эффекта меняется. Локально результаты статьи не воспроизводились.

**Применимость:** предварительный shortlist — dsh-runtime, agent-skills, agent-config; только документальные гипотезы. Paper2Project: ANALYSIS_ONLY, независимого review и измеренного project benefit нет. Не разрешает изменение исходников или контрольных контрактов.

[Датированный обзор и матрица](../reviews/freehand/2026-12-09-intake.md) · [Портфель](../portfolio/2026-12-09/review.md) · [Ограниченный итог Paper2Project](../data/results/freehand/2026-12-09-paper2project.json).
