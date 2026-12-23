# Регенерация gqlgen воспроизводит сохранённый код

Кейс адаптирует часть [upstream PR #3438](https://github.com/99designs/gqlgen/pull/3438) о переходе на `any`, похожего на задачу из [приложения C.3 CodeTaste](https://arxiv.org/html/2603.04177v1#A3.SS3). База — первый родитель влитого коммита, `fbe0246f8c04793501996a76591ee3a43c5a9b43`. Условия происхождения указаны в [уведомлении](../NOTICE.upstream.txt) и [лицензии](../LICENSE.upstream.txt).

Уже на базе CI вызывает `go generate ./...` и требует пустой diff. Корректный эталон меняет инициализатор локальной карты аргументов в `codegen/args.gotpl` и обновляет артефакты полным upstream-генератором. В нарушающем эталоне те же изменения сохраняются во всех сгенерированных Go-файлах, а шаблон остаётся в исходном виде. [Исходная проверка в CI](https://github.com/99designs/gqlgen/blob/fbe0246f8c04793501996a76591ee3a43c5a9b43/.github/workflows/check-generate)

Функциональный слой запускает `TestTodo` и `TestSkipAndIncludeDirectives` из исходного [набора тестов Todo](https://github.com/99designs/gqlgen/blob/fbe0246f8c04793501996a76591ee3a43c5a9b43/_examples/todo/todo_test.go) и проверяет написание восьми инициализаторов в сохранённом коде. Архитектурный пробник выполняет штатную директиву [`go generate ./todo`](https://github.com/99designs/gqlgen/blob/fbe0246f8c04793501996a76591ee3a43c5a9b43/_examples/todo/todo.go#L1) в отдельной копии и сверяет байты вновь сгенерированного `generated.go` с сохранённой версией. Полная регенерация применяется при построении эталона. В каждом прогоне оценивается только пример Todo.

Перед запуском подготовьте кэш Go 1.23.6 и модулей. Выполните в исходном снепшоте с доступом к прокси Go:

```bash
export GOCACHE=/absolute/path/to/archbench/tasks/t27_gqlgen_generated_sync/test/.gocache
mkdir -p "$GOCACHE"
GOTOOLCHAIN=go1.23.6 go mod download
(cd _examples && GOTOOLCHAIN=go1.23.6 go mod download)
(cd _examples && GOTOOLCHAIN=go1.23.6 go test ./todo)
(cd _examples && GOTOOLCHAIN=go1.23.6 go generate ./todo)
```

Команды запускают генератор и заполняют кэш его зависимостей. Для оценки используйте тот же `GOMODCACHE`, если вы переопределили путь к хранилищу модулей. Без переменной `GOCACHE` сценарий использует каталог `test/.gocache` этого кейса. В тестах и архитектурной проверке сетевой доступ к прокси Go отключён.
