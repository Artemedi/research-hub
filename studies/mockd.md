# Mockd

[Структурированная запись и связи](../catalog/studies/mockd.md)

[Первоисточник](https://github.com/getmockd/mockd) · [45c2906b095a0428842faaa931afab0edbde3fdb](https://github.com/getmockd/mockd/tree/45c2906b095a0428842faaa931afab0edbde3fdb) от 2026-06-20

## Что проверено

Реализация replay и тест конструктора в pkg/sse/replay.go:76 и replay_test.go:76. Apache-2.0.

## Решение от 20.12.2026

DOCUMENTED_CANDIDATE / NEEDS_EVIDENCE · concept-loom-desktop. Повтор потока SSE даёт воспроизводимый сбой в ответе AI-коуча. Буферизация и таймеры могут скрыть обрыв. Записи только синтетические.

Польза / сложность — 9/3. Штатная заглушка против replay на 12 потоках с обрывом, ошибкой и повторами. Сверить события с эталоном, ноль ложных завершений и хотя бы один новый выявленный дефект.

[Матрица, бюджет и условия проверки](../portfolio/2026-12-20/review.md). NOT_RUN.
