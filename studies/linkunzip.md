# LinkUnzip — локальное выборочное извлечение из больших архивов

[Структурированная запись и связи](../catalog/studies/linkunzip.md)

## Источник

- Repository: https://github.com/CincaAlex/LinkUnzip
- Website: https://linkunzip.app/
- Обнаружено: 2026-12-18
- Лицензия: GPL-3.0-or-later

## Возможности

Chrome/Edge/Brave extension читает индекс ZIP по HTTP Range Requests и получает только выбранные entries. Поддерживаются ZIP64, nested archives, password-protected ZIP, resume, CRC-32/size validation, previews и optional Windows helper.

## Доказательность

- Browser-only extraction, partial requests, path traversal checks and local processing — VERIFIED from source and privacy documentation.
- Авторские benchmark numbers — AUTHOR_STATED.
- CRC-32 подтверждает целостность относительно архива, но не происхождение файла.
- Zip-bomb resistance and large-scale resource limits — NEEDS_EVIDENCE.
- Windows helper supply-chain safety — NEEDS_EVIDENCE.

## Project fit

Высокое соответствие AKUZ incident bundles, Research Hub fixtures и HolmesGPT read-only RCA pilot. Основной рекомендуемый режим — browser-only на Bazzite.

## Решение

Добавить в портфель как локальный инструмент выборочного извлечения файлов из больших архивов. Не использовать Windows helper до отдельной проверки подписи, хэшей и native messaging.
