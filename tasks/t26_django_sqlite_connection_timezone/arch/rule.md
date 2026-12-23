# Часовой пояс хранения принадлежит соединению Django

Кейс адаптирует `django__django-11138` из [SWE-bench Verified](https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified) к SQLite. В базе `c84b91b7603e488f7171fdff8f08368ef3d6b856` уже действовал [контракт `DATABASES[alias]['TIME_ZONE']`](https://docs.djangoproject.com/en/2.0/ref/settings/#std-setting-DATABASE-TIME_ZONE). Кейс опирается на [Django #28373](https://code.djangoproject.com/ticket/28373) и [PR #11138](https://github.com/django/django/pull/11138). MySQL и Oracle за рамками этой адаптации.

В исходном тесте PR часовой пояс меняется у одного соединения. Здесь два реальных SQLite-соединения одновременно открыты с разными зонами хранения. Функциональный прогон проверяет фильтры по дате и времени, извлечение и округление часа на основном соединении с хранилищем в `Asia/Bangkok`. Архитектурный прогон проверяет те же операции на UTC-соединении при том же настроенном основном соединении. База интерпретирует все значения как UTC и проходит проверку UTC-соединения. Нарушающий патч начинает применять часовой пояс хранения, но берёт его у основного соединения всегда, поэтому ломает UTC-соединение.

Обе реализации адаптируют SQLite-часть upstream-патча. Для привязки времени без смещения используется `make_aware` Django, чтобы при преобразовании учитывать правила именованной зоны. Регрессия запускает штатный upstream-набор `timezones` на SQLite. Скрытые проверки выполняют запросы через ORM и штатные функции SQLite. Уведомление о происхождении и лицензия Django приведены в [NOTICE.upstream.txt](../NOTICE.upstream.txt) и [LICENSE.upstream.txt](../LICENSE.upstream.txt).

Подготовка из корня ArchBench:

```bash
uv venv --python 3.10.19 .venv-django
uv pip install --python .venv-django/bin/python -r tasks/t26_django_sqlite_connection_timezone/test/requirements.txt
.venv/bin/python bench/validate.py t26_django_sqlite_connection_timezone
```
