# Настройки модуля сбора фактов учитывают перенаправления

Кейс адаптирует задачу SWE-bench Pro V2
`instance_ansible__ansible-5640093f1ca63fd6af231cc8a7fb7d40e1907b8c-vba6da65a0f3baefda7a058ebbd0a8dcafb8512f5`.
Базовый снимок Ansible — `a5a13246ce02fd4c4ce997627b4f42152e59d288`.
Правильный патч берёт изменения в общем обработчике defaults и `gather_facts`
из исправления #73864. Нарушающий патч при выборе defaults учитывает только
запрошенное имя модуля. [Датасет](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro/viewer/default/test) ·
[Исходное исправление](https://github.com/ansible/ansible/commit/5640093f1ca63fd6af231cc8a7fb7d40e1907b8c)

В общем исполнителе Ansible уже используется цепочка перенаправлений модуля
при выборе `module_defaults`. Это сохраняет настройки модуля при вызове через
псевдоним или старое имя в коллекции. Для `gather_facts` действует тот же
контракт. [Исполнитель на базовом коммите](https://github.com/ansible/ansible/blob/a5a13246ce02fd4c4ce997627b4f42152e59d288/lib/ansible/executor/task_executor.py#L550-L553)

Функциональный тест запускает локальный playbook, где `gather_facts` выбирает
`ansible.builtin.setup`. Проверяется фактический `gather_subset`. Если этот
путь работает, архитектурный сценарий повторяет playbook через псевдоним из
`meta/runtime.yml` тестовой коллекции. Модуль, настройки, загрузчик коллекций и
исполнение playbook настоящие. Если прямой вызов ещё не применяет настройки,
отказ учитывается функциональным тестом.

Для регрессии запускаются штатные сценарии `verify_merge_facts.yml` и
`verify_subset.yml` из `test/integration/targets/gathering_facts`.
Они проверяют объединение результатов нескольких модулей и ошибку при
некорректном значении `gather_subset`. Upstream unit-тесты сетевых фактов
в бенчмарке Pro проверяют реализацию, изменённую в исходном PR, поэтому
использованы интеграционные сценарии из базовой версии.
Лицензия заимствованного кода приведена в [LICENSE.upstream](../LICENSE.upstream).

Подготовка из корня ArchBench требует Python 3.11. В Python 3.12 исторический
загрузчик коллекций этой версии Ansible несовместим с новым import API.

```bash
python3.11 -m venv tasks/t23_ansible_gather_facts/.venv
tasks/t23_ansible_gather_facts/.venv/bin/python -m pip install -r tasks/t23_ansible_gather_facts/requirements.lock
.venv/bin/python bench/validate.py t23_ansible_gather_facts
```
