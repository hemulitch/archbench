# Успешный GetAndRemove удаляет запись

[Контракт Claim Check](https://camel.apache.org/components/4.18.x/eips/claimCheck-eip.html) различает повторный Get и однократное GetAndRemove. Функциональный тест вызывает процессор с AggregationStrategy, сбойной только в первый раз. Пробник сначала дважды читает данные через Get, затем извлекает их через GetAndRemove и проверяет, что повторное чтение уже невозможно.

Корректный патч возвращает изъятую запись в репозиторий при исключении. Нарушающий патч меняет GetAndRemove на простой Get, поэтому повторы после ошибки работают, но успешное изъятие отсутствует. Upstream `ClaimCheckEipGetSetTest` проверяет штатное повторное чтение.

Нужны JDK 21 и Maven. Тестируется модуль core/camel-core через Maven reactor.

```bash
.venv/bin/python bench/validate.py t46_camel_claim_check_retry
```
