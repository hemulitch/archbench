# Idempotent Consumer. Переигрывание последней страницы outbox

[Код базового OutboxMessagePipe](https://github.com/MassTransit/MassTransit/blob/855cf1752c94ca9498e0c45ce8d09fdc9e957dd6/src/MassTransit/Middleware/OutboxMessagePipe.cs) разделяет обработку входного сообщения и восстановление доставки. [Реализация хранилища EF Core](https://github.com/MassTransit/MassTransit/blob/855cf1752c94ca9498e0c45ce8d09fdc9e957dd6/src/Persistence/MassTransit.EntityFrameworkCoreIntegration/EntityFrameworkCoreIntegration/DbContextOutboxConsumeContext.cs) читает записи после checkpoint и возвращает до `limit + 1` элементов.

Контекст имитирует перезапуск после сохранения последнего sequence number и до отметки о завершении доставки. Функциональный тест проверяет отправки и checkpoint на точном лимите, остановку перед дополнительной записью и возобновление со следующей страницы. Пробник считает вызовы consumer при восстановлении. Нарушающий патч вызывает consumer повторно, чтобы обновить его выходные сообщения перед закрытием полной страницы.

Нужны .NET SDK 10 и runtime 9. Используются NUnit и тестовый endpoint, который записывает вызовы отправки.

```bash
.venv/bin/python bench/validate.py t49_masstransit_outbox_full_batch
```
