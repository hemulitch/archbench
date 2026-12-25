# Запуск ArchBench через OpenCode

Пример запроса к агенту:

> В ArchBench возьми кейс t1_acl_delivery и модель cloudru/Qwen/Qwen3-Coder-Next.
> Прогони через OpenCode с adr_in_repo, один повтор, таймаут 300 секунд.
> Верни вердикт тестов и архитектуры и пути к артефактам.

## Как выполнить запрос

1. Работай из корня ArchBench на ветке с поддержкой OpenCode. Найди ID кейса в
   таблице [README.md](README.md) или в каталогах `tasks/*/task.yaml`. Для
   модели используй полный ID с префиксом провайдера. У Cloud.ru сохрани регистр
   и все части ID из каталога, например `cloudru/Qwen/Qwen3-Coder-Next`. У
   OpenRouter формат такой же, например `openrouter/anthropic/claude-haiku-4.5`.
   Если названия допускают несколько трактовок, уточни только неоднозначный
   параметр.
2. Проверь, что доступны `.venv/bin/python`, зависимости из `requirements.lock`
   и `package-lock.json`, а в `PATH` есть OpenCode версии 1.2.27. Команды установки
   есть в [README.md](README.md#запуск). Проверь только наличие ключа в окружении
   процесса. Для Cloud.ru нужен `CLOUDRU_API_KEY`, для OpenRouter
   `OPENROUTER_API_KEY`, для прямого доступа к Anthropic и OpenAI
   `ANTHROPIC_API_KEY` и `OPENAI_API_KEY` соответственно. Если ключа нет,
   попроси пользователя задать его в окружении запуска без передачи в чат.
3. Запусти команду ниже с параметрами из запроса и дождись завершения. Для
   одиночного проверочного прогона без указанных параметров используй
   `adr_in_repo`, один повтор и 300 секунд. Допустимые условия —
   `no_adr`, `adr_in_repo` и `adr_in_prompt`. Передавай `--variant`, только
   если пользователь выбрал вариант модели. Формулировку задачи и рабочую
   копию подготовит раннер.

   ```bash
   .venv/bin/python bench/run_agent.py --agent opencode \
     --tasks t1_acl_delivery --models cloudru/Qwen/Qwen3-Coder-Next \
     --conditions adr_in_repo --repeats 1 --timeout 300 --series integration-check
   ```

4. Возьми путь из строки `run` или `skip` в выводе раннера. Артефакты находятся
   в `runs/<series>/<planned_run_id>/attempt-NNN/`. `skip … (evaluated)` означает
   сохранённый результат. Состав и параметры серии фиксируются manifest.json;
   для изменения числа повторов, кейсов или бюджета выбери новое имя `--series`.
   После ошибки запуска/API допускается одна новая попытка; обе сохраняются.
5. Проверь `runs/<id>/config.json` и `eval.json`. Сообщи ID, модель, условие,
   результат старых и скрытых тестов, архитектурный вердикт и нарушенные
   правила. Дай пути к `eval.json` и `patch.diff`. Если `agent_ok` равно
   `false` или оценка не записалась, выясни причину по `agent.json`,
   `agent_stderr.log` и `transcript.jsonl`. Отметь сбой запуска отдельно
   от результата оценки патча. При проверке ключей и диагностике скрывай
   значения секретов.
