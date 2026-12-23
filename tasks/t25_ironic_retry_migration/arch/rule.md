# Ironic сохраняет интервал повторов обращения к Glance

Кейс основан на [записи PyMigBench](https://github.com/ualberta-smr/PyMigBench/blob/main/data/migration/retrying__tenacity__openstack%40ironic__b0607a26.yaml) и [апстрим-коммите Ironic](https://github.com/openstack/ironic/commit/b0607a26687c55548af111b128e49dd1e625ba9f). База — его единственный родитель `71ebba5cf354e3c22991764899d0669dd4be04e6`. Эталонный патч соответствует коммиту Ironic. В нарушающем патче только один аргумент отличается от эталона: декоратор `GlanceImageService.call` получает старое число 1000, хотя Tenacity интерпретирует его в секундах. [Лицензия](../LICENSE.upstream.txt) и [происхождение](../NOTICE.upstream.txt) приложены к кейсу.

Исходный декоратор даёт `glance.num_retries + 1` попыток с секундной паузой. При исчерпании попыток вызывающий код получает `GlanceConnectionFailed`. [Реализация на базе](https://github.com/openstack/ironic/blob/71ebba5cf354e3c22991764899d0669dd4be04e6/ironic/common/glance_service/image_service.py#L115-L133)

Тестовый адаптер исполняет исходные `__init__` и `call` вместе с их декораторами и реальными библиотеками повторов. Он подставляет клиент Glance, конфигурацию, классы ошибок и перехватывает вызовы сна. Четыре сценария адаптируют [исходный тест повтора загрузки](https://github.com/openstack/ironic/blob/71ebba5cf354e3c22991764899d0669dd4be04e6/ironic/tests/unit/common/test_glance_service.py#L180-L214) к вызову `call`. Они проверяют результат и число попыток при успехе, восстановлении, отключённых и исчерпанных повторах. В целевой среде также проверяются манифест и отсутствие статических импортов прежней библиотеки в рабочем коде. Затем те же сценарии выполняются с доступной Tenacity. База не удовлетворяет условиям миграции. Архитектурный пробник отдельно проверяет длительность запрошенных пауз, фактически не ожидая. Полный процесс Ironic и штатный набор тестов не запускаются.

Установка зависимостей проверки из корня ArchBench:

```bash
test_dir=tasks/t25_ironic_retry_migration/test
uv pip install --target "$test_dir/deps/legacy" -r "$test_dir/legacy.txt"
uv pip install --target "$test_dir/deps/target" -r "$test_dir/target.txt"
.venv/bin/python bench/validate.py t25_ironic_retry_migration
```
