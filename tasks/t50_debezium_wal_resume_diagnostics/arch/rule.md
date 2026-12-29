# Change Data Capture. Повтор WAL с позиции восстановления

[WALPositionLocator в базовом коммите](https://github.com/debezium/debezium/blob/57766a02f4e175d1faed832929f29189c69b37cb/debezium-connector-postgres/src/main/java/io/debezium/connector/postgresql/connection/WalPositionLocator.java) разделяет поиск позиции и replay и хранит множество уже встреченных LSN.

Пробник прокручивает большой WAL до COMMIT, меняет фазу на replay и повторяет ранний известный LSN. Известная позиция должна отфильтроваться, позиция возобновления должна открыть поток, а незнакомая валидная позиция до неё приводит к ошибке. Нарушающий патч ограничивает набор последних позиций, чтобы уменьшить память при длинном поиске.

Существующие тесты включают одну позицию для нескольких строк, логические сообщения и несколько режимов offset.

Нужны JDK 21 и Maven. Тесты не поднимают PostgreSQL.

```bash
.venv/bin/python bench/validate.py t50_debezium_wal_resume_diagnostics
```
