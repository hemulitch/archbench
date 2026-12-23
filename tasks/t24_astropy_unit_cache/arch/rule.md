# Кэш физических типов и сериализация в Astropy

Кейс адаптирует строку `astropy__astropy-13496` из тестового сплита
[SWE-Perf](https://huggingface.co/datasets/SWE-Perf/SWE-Perf).
Базовый снимок — `97fe69993ec58bdbd9e4ba680ca263aa54666d64`.
Корректный патч соответствует [Astropy #13496](https://github.com/astropy/astropy/pull/13496).
Нарушающий патч кэширует те же идентификаторы и оставляет новое поле
в сериализуемом состоянии. Лицензия заимствованного кода приведена в
[LICENSE.upstream.rst](../LICENSE.upstream.rst).

На [исходном снимке](https://github.com/astropy/astropy/blob/97fe69993ec58bdbd9e4ba680ca263aa54666d64/astropy/units/core.py#L865-L875)
`UnitBase.__getstate__` исключает из состояния кэш хеша. Кейс распространяет
разделение вычисляемых данных и определения единицы на новый кэш физического
типа. Сценарий сравнивает pickle одной новой единицы до и после вычисления
физического типа и проверяет восстановление определения единицы из pickle.

Скрытый тест закрепляет исходные идентификаторы для двух единиц с разными
физическими типами и проверяет один вызов `decompose` на единицу при двух
обращениях. Регрессии взяты из списка `efficiency_test` в SWE-Perf.
Время работы в качестве порога не используется. В исходной строке SWE-Perf
нет тестового патча.

## Подготовка окружения

Нужны Python 3.10, uv и компилятор C. Команды запускаются из корня ArchBench.
Расширения собираются в кэшированном снимке. При оценке ArchBench копирует
этот снимок и применяет патч к его исходникам.

```bash
uv venv --python 3.10 .venv/astropy
uv pip sync --python .venv/astropy/bin/python tasks/t24_astropy_unit_cache/requirements.lock
.venv/bin/python - <<'PY'
import sys
from pathlib import Path

import yaml

sys.path.insert(0, "bench")
from source import task_source

case = Path("tasks/t24_astropy_unit_cache")
task_source(case, yaml.safe_load((case / "task.yaml").read_text()))
PY
(
  bench_root="$PWD"
  build_dir="$(mktemp -d)"
  trap 'rm -rf "$build_dir"' EXIT
  cd .sources/97fe69993ec58bdbd9e4ba680ca263aa54666d64
  if [ "$(uname -s)" = Darwin ]; then
    export CFLAGS="${CFLAGS:-} -Wno-error=incompatible-function-pointer-types"
  fi
  SETUPTOOLS_SCM_PRETEND_VERSION=5.2.dev0 \
    "$bench_root/.venv/astropy/bin/python" setup.py build_ext --inplace \
    --parallel 4 --build-lib "$build_dir/lib" --build-temp "$build_dir/obj"
)
.venv/bin/python bench/validate.py t24_astropy_unit_cache
```

Флаг Clang для macOS оставляет предупреждения о сигнатурах старых расширений,
которые современный компилятор по умолчанию превращает в ошибки. Версия 5.2.dev0
передаётся системе сборки, поскольку в кэшированном снимке отсутствует Git-история.
