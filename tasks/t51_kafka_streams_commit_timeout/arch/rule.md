# Transactional Client. Очистка после неоднозначного commit

[StreamsProducer в базовом коммите](https://github.com/apache/kafka/blob/36e4530bcd158751a6fdd88921b5177dda4a1ad3/streams/src/main/java/org/apache/kafka/streams/processor/internals/StreamsProducer.java) хранит признак открытой транзакции для commit и abort. Нарушающий эталон служит отрицательным контролем архитектурного чекера.

MockProducer держит открытыми результат обработки и смещение. После таймаута commit пробник вызывает dirty-close через abortTransaction и требует удаления обеих групп данных с сохранением пустой commit history. Нарушающий патч снимает признак открытой транзакции при обработке ошибки commit. Тесты не требуют Kafka-брокера.

Нужны JDK 21 и Gradle через upstream wrapper.

```bash
.venv/bin/python bench/validate.py t51_kafka_streams_commit_timeout
```
