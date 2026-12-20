# LSP Enforcement Kit

[Структурированная запись и связи](../catalog/studies/lsp-enforcement-kit.md)

[Первоисточник](https://github.com/nesaminua/claude-code-lsp-enforcement-kit) · [858f345341198b8019b746763c4a90291a862d73](https://github.com/nesaminua/claude-code-lsp-enforcement-kit/tree/858f345341198b8019b746763c4a90291a862d73) от 2026-12-19

## Что проверено

hooks/big-read-guard.js:27 предусматривает запрет. tests/csharp.test.js:30 проверяет отсутствие проекта C#. MIT.

## Решение от 20.12.2026

DOCUMENTED_CANDIDATE / NEEDS_EVIDENCE · agent-config. В шаблонах агентов можно оценить подсказку использовать LSP для поиска символов. Жёсткое ограничение ломает поиск текста, SQL и работу при недоступном сервере.

Польза / сложность — 6/4. Обычный поиск против рекомендации LSP на 20 задачах с ручным перечнем ссылок. Сократить объём чтения на 20% без потери полноты, включая выключенный LSP.

[Матрица, бюджет и условия проверки](../portfolio/2026-12-20/review.md). NOT_RUN.
