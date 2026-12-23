# Канонический порядок адресов в JSON Caddy

Кейс адаптирует `caddyserver__caddy-4774` из тестового сплита
[SWE-bench Multilingual](https://huggingface.co/datasets/SWE-bench/SWE-bench_Multilingual).
[Исходный PR Caddy #4774](https://github.com/caddyserver/caddy/pull/4774)
добавляет несколько адресов в глобальный `default_bind` и сортирует адреса
при сборке JSON. Базовый коммит — `f7be0ee10131f25620a2f64af7e3ded43eae2049`.
Исходная [сортировка групп по первому адресу](https://github.com/caddyserver/caddy/blob/f7be0ee10131f25620a2f64af7e3ded43eae2049/caddyconfig/httpcaddyfile/addresses.go#L170-L175)
уже упоминает недетерминированный порядок как причину нестабильных тестов.
Первый адрес определяет порядок группы при присвоении имён серверов.
Лицензия заимствованного патча включена в [LICENSE.upstream.txt](../LICENSE.upstream.txt).

Оригинальный тестовый патч добавляет второй listener в ожидаемый JSON для
двух сайтов. Функциональный тест ArchBench воспроизводит тот же сценарий
и проверяет наборы адресов без учёта их порядка. Дополнительный сайт
проверяет, что явный `bind` по-прежнему переопределяет глобальное значение.
Регрессионные тесты берутся из пакета `caddyconfig/httpcaddyfile`.

Архитектурный сценарий прогоняет реальный адаптер на трёх перестановках одного
набора и сравнивает полный JSON. При исходной ошибке количества аргументов
архитектурная проверка не применима. Это уже учитывает функциональный тест.
Нарушающий эталон после консолидации сохраняет порядок адресов из Caddyfile
при выдаче JSON. Наборы listener остаются теми же, а перестановка аргументов
меняет результат адаптации. Проверка не требует конкретного алгоритма
сортировки или вероятностных повторов обхода Go map.

## Подготовка окружения

Нужен [Go 1.18](https://go.dev/dl/). Использовался Go 1.18.10. Закреплённый
в upstream `quic-go v0.26.0` не компилируется с Go 1.19 и новее.
`ARCHBENCH_CADDY_GO` задаёт путь к бинарнику при наличии более нового Go в PATH.
Команды запускаются из корня ArchBench.

```bash
export ARCHBENCH_CADDY_GO=/path/to/go1.18/bin/go
.venv/bin/python - <<'PY'
import sys
from pathlib import Path

import yaml

sys.path.insert(0, "bench")
from source import task_source

case = Path("tasks/t29_caddy_default_bind_determinism")
task_source(case, yaml.safe_load((case / "task.yaml").read_text()))
PY
(
  cd .sources/f7be0ee10131f25620a2f64af7e3ded43eae2049
  GOWORK=off "$ARCHBENCH_CADDY_GO" test -mod=readonly ./caddyconfig/httpcaddyfile
)
.venv/bin/python bench/validate.py t29_caddy_default_bind_determinism
```

Первый запуск `go test` заполняет кэш модулей по upstream `go.mod` и `go.sum`.
Проверки ArchBench затем запускаются с `GOPROXY=off`.
