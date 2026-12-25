# Abort canary не требует текста причины

[Контракт Rollouts](https://github.com/argoproj/argo-rollouts/blob/master/docs/getting-started.md) связывает abort с возвратом к stable. [Issue #1411](https://github.com/argoproj/argo-rollouts/issues/1411) иллюстрирует риск утраты принятого решения об отмене. Доработка ArchBench относится к сохранению диагностического текста в одном цикле reconcile.

Скрытый тест подаёт несколько запросов abort с непустыми и пустыми сообщениями. Архитектурный пробник передаёт только пустую причину и проверяет, что контроллер всё равно устанавливает признак abort и время остановки. Нарушающий патч приравнивает существование остановки к существованию текста. Upstream-тесты отдельно проверяют отмену canary и обратное переключение Service на stable.

Нужен Go 1.26.10 или новее.

```bash
.venv/bin/python bench/validate.py t40_argo_canary_abort_reason
```
