# Portfolio fit — LinkUnzip

| Исследование | Целевой проект | Причина | Ограничения | Следующий тест | Статус |
|---|---|---|---|---|---|
| LinkUnzip | AKUZ incident investigation | Выборочное извлечение логов и evidence из больших ZIP без полной загрузки | zip bombs, authenticity and password handling require tests | compare selected file with full-download SHA-256 | SHORTLIST |
| LinkUnzip | Research Hub | Подготовка минимальных fixtures из больших artifacts | browser storage and archive provenance | range-request and checksum replay | QUALIFIED FOR LOCAL USE |
| LinkUnzip | HolmesGPT pilot | Сбор только нужных log/JSONL files для read-only RCA bundles | no direct integration, still manual preparation | prepare frozen incident bundle | HYPOTHESIS |

## Decision

Include as a local utility. Browser-only mode is preferred. Windows helper remains outside the approved baseline.
