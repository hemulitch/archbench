# Cursor Pagination. Продолжение с сортировкой по _shard_doc

Пробник отправляет следующую страницу с составным курсором из timestamp и _shard_doc. Он проверяет, что запрос без PIT отклоняется, а с PIT проходит. Нарушающий патч разрешает составной курсор без PIT, полагаясь на основной ключ сортировки даже при наличии shard-local tie-breaker.

Нужны JDK 21 и Gradle через upstream wrapper. Тесты не поднимают кластер.

```bash
.venv/bin/python bench/validate.py t52_opensearch_cursor_validation
```
