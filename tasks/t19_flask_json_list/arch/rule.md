# Настраиваемый JSON-кодировщик для ответов view

[PR #4672](https://github.com/pallets/flask/pull/4672) добавил автоматическое
преобразование списка, возвращённого view, в JSON-ответ. База — первый
родитель [коммита слияния](https://github.com/pallets/flask/commit/559a8458c4187b3cc12b1ea5a92a393c7fbdc765).
До PR [контракт JSONEncoder](https://github.com/pallets/flask/blob/1626aff602e3316642e69927333041370095c321/src/flask/json/__init__.py#L32-L33)
уже позволял приложению или blueprint назначить собственный кодировщик.
[Выбор кодировщика](https://github.com/pallets/flask/blob/1626aff602e3316642e69927333041370095c321/src/flask/json/__init__.py#L66-L82)
отдаёт приоритет настройке blueprint на его маршрутах.

Корректный патч использует существующий `jsonify` для списков. Нарушающий
патч возвращает тот же JSON для стандартных значений и принудительно
использует стандартный кодировщик для автоматически обработанных списков.
Сценарий вызывает обычные маршруты и маршруты blueprint через Flask test
client. Кодировщики преобразуют маркер в разные строки, поэтому проверка
видит, какую настройку применил Flask. На исходном коммите сценарий
проверяет существующий путь явного `jsonify`.

Кейс использует `tests/test_json.py` и тест `test_response_types` без
сетевых запросов. Лицензия на upstream-изменения приведена в
[LICENSE.upstream.rst](../LICENSE.upstream.rst).

Подготовка отдельной среды из корня ArchBench на Python 3.12:

```sh
python3.12 -m venv .venv-flask
.venv-flask/bin/python -m pip install -r tasks/t19_flask_json_list/requirements.lock
```

Старая версия Flask требует Werkzeug 2.2.3. Параметр `-W ignore::DeprecationWarning`
в конфигурации данного кейса позволяет запускать исходные тесты на Python 3.12
с устаревшими импортами Flask и Werkzeug.
