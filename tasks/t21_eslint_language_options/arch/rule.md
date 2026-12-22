# Языково-нейтральная конфигурация ESLint

[Руководство на исходном коммите](https://github.com/eslint/eslint/blob/902e70713de1ab67ede9ef8a3836fd2d09a759e5/docs/src/extend/languages.md)
описывает языково-нейтральное ядро и языковые объекты, ответственные за семантику языка.
Общий flat config вызывает интерфейс выбранного языка. Нормализация опций
Espree и ECMAScript принадлежит JavaScript-модулю.

Кейс основан на [ESLint #19104](https://github.com/eslint/eslint/pull/19104).
База — первый родитель [влитого коммита](https://github.com/eslint/eslint/commit/01557cec24203be72222858a3912da0a474ac75c).
Корректный патч использует реализацию из PR. Нарушающий патч выполняет те же
преобразования для JavaScript прямо в общем `Config`, сохраняя вызов
нормализатора пользовательского языка. Сценарий анализирует AST
`lib/config/config.js`: ищет обращения к специфичным для JavaScript
опциям и прямые импорты JavaScript-модуля или Espree. Старый путь eslintrc
остаётся вне проверки.

Запускаются исходные тесты `tests/lib/linter/linter.js`,
`tests/lib/config/flat-config-helpers.js` и `tests/lib/config/flat-config-schema.js`.
Тесты `flat-config-array.js`, чьи ожидаемые значения меняет сам PR, в исходный
набор не входят. Новые проверки используют реальную конфигурацию ESLint для
JavaScript и минимальный сторонний языковой объект.

Перед запуском установите зафиксированные зависимости отдельного тестового раннера:

```bash
npm ci --prefix tasks/t21_eslint_language_options/test --ignore-scripts --legacy-peer-deps
```

Этот набор проверен на Node.js 25.8.1. Установленные модули используются из
каталога тестового раннера, а исходники берутся из временной копии кандидата.
[Лицензия MIT](../LICENSE.upstream).
