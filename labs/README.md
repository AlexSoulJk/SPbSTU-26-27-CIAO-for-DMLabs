# Оформление лабораторных работ CIAO

Все студенческие лабораторные работы размещаются в каталоге `labs`.
Для каждой работы сначала создаётся каталог студента с его фамилией, внутри
него --- отдельный каталог реализуемого алгоритма.

## Именование каталогов

- каталог студента называется его фамилией в нижнем регистре латиницей.
- каталог алгоритма получает краткое содержательное имя в `snake_case`,
  например `array_sum`, `binary_search` или `shunting_yard`;
- одну реализацию алгоритма нельзя размещать непосредственно в `labs` или
  смешивать с другой реализацией в том же пакете.

Таким образом, путь к лабораторной имеет вид:

```text
labs/<surname>/<algorithm_name>/
```

Например:

```text
labs/ivanov/array_sum/
```

## Рекомендуемая структура лабораторной

```text
labs/
    README.md
    <surname>/
        __init__.py
        <algorithm_name>/
            __init__.py          # компактные экспорты предметных типов
            contracts.py         # общие DTO Controller/View/Window
            automatos/
                __init__.py
                controller.py    # Controller и его AutomatonContext
                view.py          # View и его AutomatonContext
            ui/
                __init__.py
                window.py        # конкретный Window без доступа к Runtime
            program.py           # AutomatonObject, Connection и build_program()
            headless_run.py      # необязательный запуск без GUI
            interactive_run.py   # wiring Runtime, UIConnection и Window
```

Имена файлов автоматов можно уточнять предметным префиксом, например
`sum_controller.py`, если в работе потенциально несколько Controller. При этом
внутри одного каталога алгоритма должна оставаться одна актуальная сборка
`Program`.

## Границы ответственности

- `automatos` не импортирует Runtime, Tkinter или инфраструктуру подключения;
- `ui` не получает Runtime и не читает snapshot автоматных объектов;
- `program.py` не создаёт Window и не регистрирует UI-handlers;
- `interactive_run.py` содержит только конфигурацию запуска и bindings;
- `headless_run.py` отправляет те же типизированные DTO напрямую в Runtime.

## Эталонные примеры

Готовые примеры в каталоге `examples` показывают рекомендуемое разделение
декларативной модели, сборки программы и UI:

```powershell
.venv\Scripts\python -m examples.array_sum.headless_run
.venv\Scripts\python -m examples.array_sum.interactive_run
.venv\Scripts\python -m examples.calculator.headless_run
.venv\Scripts\python -m examples.calculator.interactive_run
```

Их редактируемые ELK-диаграммы создаются общей точкой экспорта:

```powershell
.venv\Scripts\python examples\export_drawio.py
```
