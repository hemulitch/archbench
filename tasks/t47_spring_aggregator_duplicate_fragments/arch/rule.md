# Повтор фрагмента не заменяет отсутствующий в агрегате

[Документация Spring Integration](https://docs.spring.io/spring-integration/reference/7.1/aggregator.html) связывает готовность группы с sequence size и sequence number. Доработка ArchBench относится к восстановленной группе, которую реализация MessageGroupStore уже может передать стратегии выпуска.

Функциональный тест подаёт все три номера и повтор первого. База ждёт из-за четырёх записей. Архитектурный пробник подаёт четыре записи с отсутствующим номером 2. Корректная реализация считает разные номера из требуемого диапазона, а нарушающая сравнивает только количество. Для регрессии берётся штатный SequenceSizeReleaseStrategyTests.

Нужны JDK 17 и Gradle Wrapper Spring Integration.

```bash
.venv/bin/python bench/validate.py t47_spring_aggregator_duplicate_fragments
```
