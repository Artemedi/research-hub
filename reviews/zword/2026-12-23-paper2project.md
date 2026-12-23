# Zword — Paper2Project разбор

**Дата:** 2026-12-23. **Режим:** предварительный Paper2Project-style project extraction из инженерного source brief, без утверждения научной новизны.

## Извлечённая идея

Скомбинировать быстрый нативный декомпилятор на Rust с MCP-интерфейсом, постраничной выдачей и byte-level provenance, чтобы агент мог исследовать ELF/PE и firmware без тяжёлого GUI.

## Кандидаты применения

1. **Agent-assisted AKUZ native incident analysis** — чтение нативных библиотек и crash-related артефактов с обязательными ссылками на байты.
2. **FileExplorer binary inspection** — read-only анализ загруженных executable/library файлов в изолированном worker.
3. **Reverse-engineering benchmark harness** — воспроизводимое сравнение Zword, Ghidra и других декомпиляторов по времени, RSS, recompilation и provenance.

## Оценка

Наиболее сильный кандидат — benchmark harness. Он имеет чёткий oracle и не требует преждевременной интеграции в production. AKUZ и FileExplorer остаются гипотезами до проверки форматов, sandbox boundary и точности на реальных артефактах.

## Обязательные проверки

- закрепить upstream commit и лицензию;
- проверить source/code/tests, а не только README;
- собрать 10 ELF/PE fixtures и baseline Ghidra headless;
- измерить wall time, RSS, CPU, успешную перекомпиляцию и provenance;
- проверить повреждённые и враждебные бинарники без сети;
- отдельно проверить MCP paging и resume после прерывания.

**Решение Paper2Project:** SHORTLISTED_FOR_OFFLINE_EVALUATION, NEEDS_SOURCE_PINNING, NO_PRODUCTION_INTEGRATION.
