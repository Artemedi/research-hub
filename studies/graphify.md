# Graphify

[Структурированная запись и связи](../catalog/studies/graphify.md)

[Первоисточник](https://github.com/Graphify-Labs/graphify) · [05849b4d4fca94a4cba8b70501346720246106ed](https://github.com/Graphify-Labs/graphify/tree/05849b4d4fca94a4cba8b70501346720246106ed) от 2026-12-18

## Что проверено

graphify/extract.py:365 обрабатывает неоднозначные импорты. tests/test_cache_stale_import_target.py:36 проверяет удаление зависимости. MIT/Apache-2.0.

## Решение от 20.12.2026

DOCUMENTED_CANDIDATE / NEEDS_EVIDENCE · agent-config. Граф импортов может дополнить файловую выборку при ревью изменений. Устаревшие рёбра, RAM и IO индекса. Исключить внешние модели.

Польза / сложность — 8/5. Сравнить выборку файлов с локальным AST-графом на 20 изменениях Python. Ручной список зависимостей, recall +10 п.п. при том же лимите контекста и ноль ссылок на удалённые цели.

[Матрица, бюджет и условия проверки](../portfolio/2026-12-20/review.md). NOT_RUN.
