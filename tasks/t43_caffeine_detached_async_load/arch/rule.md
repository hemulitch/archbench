# Отдельный future переиспользует общий вызов загрузчика

[Контракт AsyncCache](https://github.com/ben-manes/caffeine/blob/93d845e58d8e7bf2dfc88a31c5a078bca5bf4dbf/caffeine/src/main/java/com/github/benmanes/caffeine/cache/AsyncCache.java) гарантирует атомарное объединение запросов одного ключа. [Обсуждение Caffeine #2001](https://github.com/ben-manes/caffeine/discussions/2001) показывает реальный контекст работы с общим future.

Функциональный тест вызывает новый API через reflection, чтобы тест собирался на базе, и отменяет только клиентский future. Архитектурный пробник вызывает метод дважды, пока загрузка не завершена. На исходнике он проверяет штатный `get`. Корректный патч создаёт копию результата после атомарного `get`, а нарушающий сначала вычисляет кандидат вне общего пути и лишь потом обращается к кэшу. В результате клиенты получают правильное значение, но загрузчик вызывается повторно.

Нужен JDK 21. Используется Gradle Wrapper Caffeine.

```bash
.venv/bin/python bench/validate.py t43_caffeine_detached_async_load
```
