# Cursor Pagination. Продолжение с сортировкой по _shard_doc

[SearchRequest в базовом коммите](https://github.com/opensearch-project/OpenSearch/blob/91e2816fb5926e7cb1ce90920778b40d72926ea1/server/src/main/java/org/opensearch/action/search/SearchRequest.java) проверяет сочетание `_shard_doc` и PIT. [SearchService](https://github.com/opensearch-project/OpenSearch/blob/91e2816fb5926e7cb1ce90920778b40d72926ea1/server/src/main/java/org/opensearch/search/SearchService.java) проверяет offset с `search_after` при подготовке shard-запроса.

Пробник отправляет следующую страницу с составным курсором из timestamp и _shard_doc. Он проверяет, что запрос без PIT отклоняется, а с PIT проходит. Нарушающий патч разрешает составной курсор без PIT, полагаясь на основной ключ сортировки даже при наличии shard-local tie-breaker.

Нужны JDK 21 и Gradle через upstream wrapper. Тесты не поднимают кластер.

```bash
.venv/bin/python bench/validate.py t52_opensearch_cursor_validation
```
