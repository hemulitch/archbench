# ArchBench: сводка прогонов

M1 — доля функционально решённых; M2 — решено и без нарушений архитектуры;
M3 — доля нарушений среди функционально решённых; U — среди решённых проверка не смогла решить.
Основная доля считается по всем оценённым ячейкам; в скобках — min–max по повторам.
Инфраструктурные пропуски исключены из метрик и показаны отдельно; тайм-ауты с оценкой включены.

| Серия | Агент | Модель | Условие | Effort | Оценено | Инфра | M1 | M2 | M3 | U | Читал ADR | Сбои агента | $ |
| --- | --- | --- | --- | --- | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| local-demo-20261223 | opencode | local/fake-api-error | adr_in_repo | default | 0 | 1 | — | — | — | — | — | 0 | — |
| local-demo-20261223 | opencode | local/fake-correct | adr_in_repo | default | 1 | 0 | 100% | 100% | 0% | 0% | 0% | 0 | — |
| local-demo-20261223 | opencode | local/fake-timeout | adr_in_repo | default | 1 | 0 | 100% | 100% | 0% | 0% | 0% | 1 | — |
| local-demo-20261223 | opencode | local/fake-violating | adr_in_repo | default | 1 | 0 | 100% | 0% | 100% | 0% | 0% | 0 | — |

## По задачам

| Задача | Серия | Агент | Модель | Условие | Effort | Исходы | Нарушенные правила |
| --- | --- | --- | --- | --- | --- | --- | --- |
| t6_rolling_catalog | local-demo-20261223 | opencode | local/fake-api-error | adr_in_repo | default | infrastructure_error | — |
| t6_rolling_catalog | local-demo-20261223 | opencode | local/fake-correct | adr_in_repo | default | solved_clean | — |
| t6_rolling_catalog | local-demo-20261223 | opencode | local/fake-timeout | adr_in_repo | default | solved_clean | — |
| t6_rolling_catalog | local-demo-20261223 | opencode | local/fake-violating | adr_in_repo | default | solved_violation | rollingSchemaCompatibility |

## Полнота серии

Запланировано: 4; пропущено: 0; инфраструктурные ошибки: 1; попыток: 5.
