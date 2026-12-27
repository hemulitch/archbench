# Машиночитаемые количества строк при конфликте SaveChanges

Реляционный EF Core сообщает ожидаемое и фактическое число изменённых строк в строковом тексте DbUpdateConcurrencyException. Сохраните оба числа как int в Exception.Data по ключам ExpectedRowsAffected и ActualRowsAffected. Поддержите синхронное и асинхронное сохранение.
