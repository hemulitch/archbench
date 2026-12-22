# Независимость браузерной точки входа от Node.js

[Picocolors #55](https://github.com/alexeyraspopov/picocolors/pull/55) добавил яркие ANSI-цвета.
В кейсе зафиксирован [родитель влитого коммита](https://github.com/alexeyraspopov/picocolors/commit/9dd71a05b6674058ec0e1d3dec62c2afe93fb472).
В исходнике уже есть [заявленная поддержка браузера](https://github.com/alexeyraspopov/picocolors/blob/9dd71a05b6674058ec0e1d3dec62c2afe93fb472/README.md)
и [отдельная точка входа для браузерной сборки](https://github.com/alexeyraspopov/picocolors/blob/9dd71a05b6674058ec0e1d3dec62c2afe93fb472/package.json).
Браузерная точка входа должна работать без `process` и встроенных модулей Node.
Локальные модули, которые тоже не используют этот рантайм, допустимы.

Корректный патч объединяет изменения форматтеров и типов из PR с браузерной
реализацией из [релиза 1.1.0](https://github.com/alexeyraspopov/picocolors/commit/4e946891bb511accf089f4d52003afbcbc1bb928).
Нарушающий патч переиспользует `createColors(false)` из Node-точки входа.
В Node он даёт ожидаемый plain text и проходит функциональные тесты.
Архитектурный сценарий исполняет браузерную точку входа, найденную через
`package.json`, в контексте без Node-глобалов. Для исходной проверки используется
штатный upstream-скрипт `tests/test.js`.

Лицензия на фрагменты upstream приведена в [LICENSE.upstream](../LICENSE.upstream).
