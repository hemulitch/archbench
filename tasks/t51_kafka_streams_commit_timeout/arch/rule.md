# Transactional Client. Очистка после неоднозначного commit

MockProducer держит открытыми результат обработки и смещение. После таймаута commit пробник вызывает dirty-close через abortTransaction и требует удаления обеих групп данных с сохранением пустой commit history. Нарушающий патч снимает признак открытой транзакции при обработке ошибки commit. Тесты не требуют Kafka-брокера.

Нужны JDK 21 и Gradle через upstream wrapper.

```bash
.venv/bin/python bench/validate.py t51_kafka_streams_commit_timeout
```
