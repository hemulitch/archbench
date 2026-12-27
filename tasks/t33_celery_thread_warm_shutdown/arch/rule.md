# Тёплая остановка пула дожидается начатых задач

Кейс адаптирует [Celery #10180](https://github.com/celery/celery/issues/10180) на базе Celery 5.5.3. [Документация воркеров](https://docs.celeryq.dev/en/v5.5.3/userguide/workers.html#worker-shutdown) описывает ожидание начатой работы при тёплой остановке. На базе это свойство обеспечивается блокирующим вызовом `ThreadPoolExecutor.shutdown()`.

Скрытый тест блокирует единственный поток, ставит в очередь вторую задачу и требует её отмены вместе с отсутствием вызовов callback. Архитектурный пробник удерживает начатую задачу после входа в завершение executor и наблюдает, вернётся ли `TaskPool.stop()` до её освобождения. Корректный патч отменяет ожидающие задачи и сохраняет ожидание начатых. Нарушающий передаёт `wait=False`, отменяет те же ожидающие задачи и возвращает управление при работающем потоке.

Существующие тесты берутся из `t/unit/concurrency/test_thread.py` закреплённого upstream. Пробники выполняются без брокера и используют настоящий пул Python.

```bash
python3.12 -m venv .venv-celery
.venv-celery/bin/python -m pip install -r tasks/t33_celery_thread_warm_shutdown/test/requirements.txt
.venv/bin/python bench/validate.py t33_celery_thread_warm_shutdown
```
