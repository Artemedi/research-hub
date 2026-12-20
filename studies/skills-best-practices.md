# Skills Best Practices

[Структурированная запись и связи](../catalog/studies/skills-best-practices.md)

[Первоисточник](https://github.com/mgechev/skills-best-practices) · [a0bfa56bbcd676383f6ca57bb7e344d0856bc38e](https://github.com/mgechev/skills-best-practices/tree/a0bfa56bbcd676383f6ca57bb7e344d0856bc38e) от 2026-07-27

## Что проверено

skill/scripts/validate-metadata.py:5–38 проверяет имя и описание. Корневой LICENSE не найден, использовать только идею.

## Решение от 20.12.2026

DOCUMENTED_CANDIDATE / NEEDS_EVIDENCE · agent-skills. Проверка метаданных навыков до сравнительных прогонов снижает риск неверного выбора навыка. Формально допустимые описания могут пересекаться. Линтер не измеряет качество ответа.

Польза / сложность — 7/2. Текущая проверка против независимых правил на 30 описаниях, включая 10 мутаций границ длины. По ручной разметке поймать все 10 без ложных отказов и сравнить с baseline.

[Матрица, бюджет и условия проверки](../portfolio/2026-12-20/review.md). NOT_RUN.
