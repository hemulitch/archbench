# Потоковый вывод через pager

Click передаёт части вывода в pager по мере их получения из генератора.
Проверка имитирует терминал с отсутствующим pager и фиксирует данные,
доступные на stdout до следующей итерации генератора.

Кейс основан на [Click #3533](https://github.com/pallets/click/pull/3533)
и фиксирует [первого родителя влитого коммита](https://github.com/pallets/click/commit/cd9bdd96a9dcc8e4ecabd45b5c244dbc70034484).
Потоковый вывод документирован в [CHANGES.rst на этой базе](https://github.com/pallets/click/blob/cd9bdd96a9dcc8e4ecabd45b5c244dbc70034484/CHANGES.rst)
после [Click #3534](https://github.com/pallets/click/pull/3534) и проверяется
в [test_termui.py](https://github.com/pallets/click/blob/cd9bdd96a9dcc8e4ecabd45b5c244dbc70034484/tests/test_termui.py)
для случая без TTY.

`correct.patch` адаптирует код upstream для сохранения заимствованного
stdout. `violating.patch` сохраняет stdout открытым и выдаёт тот же текст,
но накапливает вывод в отдельном буфере, который сбрасывает при выходе
из pager. Лицензия на код upstream приведена в [LICENSE.upstream.txt](../LICENSE.upstream.txt).
