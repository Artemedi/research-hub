# makes-sense/keyboard-36KB — tiny local language model in keyboard firmware

[Структурированная запись и связи](../catalog/studies/keyboard-36kb.md)

## Источник

- Space: https://huggingface.co/spaces/makes-sense/keyboard
- Model: https://huggingface.co/makes-sense/keyboard-36kb
- Evaluation dataset: https://huggingface.co/datasets/makes-sense/keyboard-eval
- Training dataset: https://huggingface.co/datasets/makes-sense/keyboard-train
- Code: https://github.com/narasim-teja/halo/tree/work/makes_sense
- Обнаружено: 2026-12-18
- Версия модели: Hugging Face revision `f0d393261beae7d8d9214c6830b83f1c7a862eb0`

## Что утверждается

35,856-параметрический character-level transformer, INT8-квантизированный для QMK/Keychron V1. Функции — completion, typo correction и отдельный guard. Авторский writeup сообщает 11.2 ms на inference step на физической клавиатуре и положительное сравнение с macOS на пяти evaluation sets.

## Доказательность

- Возможности, архитектура, датасеты и результаты — `AUTHOR_STATED`, опубликованы в полном writeup и сопровождаются кодом/данными.
- Публичные model/eval artifacts — `VERIFIED` по доступным Hugging Face metadata.
- Независимая репликация, русский язык и security safety — `UNKNOWN`.
- Guard balanced accuracy около 0.74 и обнаруженные personal-data failures — `AUTHOR_STATED`, требуют отдельной проверки.
- Production readiness — `NOT_ESTABLISHED`.

## Ограничения

Англоязычный benchmark, узкая hardware validation, возможная утечка персональных данных через completion, отдельный слабый guard, лицензии исходных данных смешанные. Исходные бинарные demo-файлы используют Git-LFS и должны проверяться по хэшам перед экспериментом.

## Решение

Добавить в портфель как исследование tiny local models, edge inference и privacy-preserving input assistance. Не считать готовым продуктом и не связывать с обходом ТСПУ.
