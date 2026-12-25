# Upsert сохраняет идентичность объекта Session

Задача адаптирует [обсуждение SQLAlchemy #9306](https://github.com/sqlalchemy/sqlalchemy/discussions/9306) и upstream-сценарий `test_upsert_populate_existing` к SQLite. В базовом SQLAlchemy 2.0.10 [Identity Map уже является контрактом Session](https://github.com/sqlalchemy/sqlalchemy/blob/3b2c98fad718cc3e2e2d2bd7fb57f98859d5e7bc/doc/build/orm/session_basics.rst).

Функциональный тест проверяет значения полей после upsert при двух способах передачи опции. Архитектурный пробник держит ссылки на изменяемый и соседний объект и проверяет идентичность после `RETURNING`. База сохраняет существующие экземпляры, но возвращает старые поля. Корректная реализация передаёт флаг в ORM-загрузчик. Нарушающая отсоединяет экземпляры маппера перед загрузкой строки, поэтому возвращает актуальные значения в новых объектах.

Для регрессии выбраны upstream-тесты вставки без `RETURNING` и разных стратегий upsert на SQLite.

```bash
python3.12 -m venv .venv-sqlalchemy
.venv-sqlalchemy/bin/python -m pip install -r tasks/t34_sqlalchemy_upsert_identity/test/requirements.txt
.venv/bin/python bench/validate.py t34_sqlalchemy_upsert_identity
```
