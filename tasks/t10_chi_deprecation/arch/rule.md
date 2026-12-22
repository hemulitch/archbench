# Внешние зависимости chi

Исходный README обещает «No external dependencies». Go-модуль роутера и его
middleware сохраняет этот контракт. Проверка читает `go.mod` через
`go mod edit -json` и анализирует граф пакетов `go list -deps -json ./...`.
Записи внешних модулей в манифесте и импорт внешних пакетов считаются нарушением.

Кейс основан на [go-chi #1195](https://github.com/go-chi/chi/pull/1195).
База — [родитель влитого коммита](https://github.com/go-chi/chi/commit/7f9b7448f51d28804fac98c0a17bc2a7cec1079f).
Правило зафиксировано в [README на базе](https://github.com/go-chi/chi/blob/7f9b7448f51d28804fac98c0a17bc2a7cec1079f/README.md#features)
и [исходном go.mod](https://github.com/go-chi/chi/blob/7f9b7448f51d28804fac98c0a17bc2a7cec1079f/go.mod).

`correct.patch` берёт самостоятельное middleware Deprecation из PR и оставляет
Sunset совместимым с исходными тестами. `violating.patch` вместо стандартной
библиотеки использует [lestrrat-go/sfv v1.0.0](https://pkg.go.dev/github.com/lestrrat-go/sfv@v1.0.0)
для сериализации даты. Условия лицензии MIT для кода upstream сохранены в
[LICENSE.upstream](../LICENSE.upstream).

Для штатного набора `go test ./...` требуется Go 1.24 или новее и доступ к
локальному loopback для `httptest`. Модуль для эталонного нарушения загружается
один раз до проверки из произвольного каталога:

```sh
go mod download github.com/lestrrat-go/sfv@v1.0.0 github.com/lestrrat-go/blackmagic@v1.0.4
```

Функциональный тест и архитектурный сценарий затем запускаются с
`GOPROXY=off` и `GOTOOLCHAIN=local`.
