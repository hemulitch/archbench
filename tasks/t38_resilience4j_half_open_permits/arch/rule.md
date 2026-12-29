# Первый пробный запрос учитывается в лимите HALF_OPEN

Кейс основан на [контракте CircuitBreaker](https://github.com/resilience4j/resilience4j/blob/master/resilience4j-circuitbreaker/src/main/java/io/github/resilience4j/circuitbreaker/CircuitBreaker.java). [Issue #2038](https://github.com/resilience4j/resilience4j/issues/2038) описывает соседний дефект перехода. Доработка ArchBench проверяет границу времени, а не воспроизводит переполнение стека из issue.

Функциональный тест использует часы с микросекундной точностью и проверяет первый вызов точно в момент дедлайна. Отдельный пробник использует часы на одну миллисекунду позже дедлайна, где база тоже инициирует переход. В серии из четырёх попыток в этой точке должен быть получен ровно один слот. Нарушающий патч возвращает разрешение непосредственно после перехода, не уменьшая лимит HALF_OPEN.

Нужен JDK 21. Используется Gradle Wrapper исходного проекта.

```bash
.venv/bin/python bench/validate.py t38_resilience4j_half_open_permits
```
