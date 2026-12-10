# Алгоритм Евклида

Лабораторная работа по дискретной математике. Мачнев Алексей, 5030102/40202 (при необходимости исправьте данные).

Вычисляется НОД двух положительных целых чисел с помощью деления с остатком. На каждой итерации пара `(a, b)` заменяется на `(b, a mod b)`. Когда `b = 0`, НОД равен `a`. Ввод ограничен девятью цифрами для удобного отображения. Зачтённый отчёт по Евклиду не был предоставлен: если в нём используется алгоритм вычитания, перед сдачей нужно согласовать вариант.

## Устройство

- `automatos/controller.py` — контекст Model и переходы Controller. Только здесь выполняется `divmod`.
- `automatos/view.py` — View принимает команды, передаёт их Controller и публикует Presentation. `draw_completed` подтверждает отображение.
- `program.py` — общая сборка CIAO из двух автоматов и пяти связей.
- `ui/window.py` — десктопное окно; `interactive_run.py` связывает его с Runtime посредством TkConnection.
- `ui/web_window.py` — веб-представление; `web_run.py` и `session.py` связывают Streamlit с той же сборкой CIAO.
- `headless_run.py` — вычисление и трассировка в консоли.

Controller: `idle --start--> publishing --draw_completed--> ready`. Один `tick` в `ready` выполняет итерацию, после чего Controller публикует снимок и ждёт подтверждения. Если остаток равен нулю, после подтверждения переходит в `completed`; иначе возвращается в `ready`. `reset` очищает модель и возвращает в `idle` через публикацию. В View есть состояния `idle`, `pending`, `ready`, `completed`. Служебные переходы GUI не входят в счётчик `tick`. В этой модели один математический шаг соответствует одному Controller.tick.

Ручной и автоматический режимы отправляют одинаковые команды. Автоматический режим Tkinter использует `after`, Streamlit — периодический `st.fragment`. Пауза останавливает отправку следующих команд, уже начатая итерация завершается. Сброс доступен между итерациями. Каждая веб-сессия имеет отдельный Runtime; приложение предполагает стандартный режим Streamlit без требования сериализуемости session_state.

## Windows / Visual Studio

Скопируйте каталог `labs/machnev/euclidean_algorithm` в **ваш форк** [репозитория преподавателя](https://github.com/AlexSoulJk/SPbSTU-26-27-CIAO-for-DMLabs). Не заменяйте существующий каталог `labs` целиком. Если `labs/machnev/__init__.py` уже есть, оставьте его. Все команды ниже выполняются в корне репозитория (там, где `pyproject.toml` и `ciao/`).

1. Установите Python 3.11+ (рекомендуется 3.11) и Git. Для Visual Studio 2022 в Visual Studio Installer установите workload **Python development**. Tkinter входит в обычный Windows-установщик Python.
2. Откройте корневую папку репозитория через File → Open → Folder. Откройте Developer PowerShell / Terminal.
3. Создайте окружение и установите оригинальный CIAO:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pip install -r labs/machnev/euclidean_algorithm/requirements-web.txt
.\.venv\Scripts\python.exe -c "import ciao; print(ciao.__file__)"
```

4. Проверьте Tkinter и эталонный пример:

```powershell
.\.venv\Scripts\python.exe -m tkinter
.\.venv\Scripts\python.exe -m examples.array_sum.interactive_run
```

5. Запустите свою лабораторную:

```powershell
.\.venv\Scripts\python.exe -m labs.machnev.euclidean_algorithm.interactive_run
```

Для запуска отладчиком в Visual Studio выберите интерпретатор `.venv\Scripts\python.exe` в Python Environments, задайте `interactive_run.py` как Startup File (в зависимости от режима Open Folder / Python Project) и рабочую директорию — корень репозитория. При отсутствии удобной настройки запуска используйте терминал: эта команда полностью эквивалентна запуску Python. Если используется Visual Studio Code, выберите тот же интерпретатор через Python: Select Interpreter.

Веб-версия (запускайте во втором терминале):

```powershell
.\.venv\Scripts\python.exe -m streamlit run labs/machnev/euclidean_algorithm/web_run.py
```

Откройте локальный адрес из терминала, обычно `http://localhost:8501`. Для остановки сервера — Ctrl+C. Веб-версия является дополнительным интерфейсом, обязательный десктоп запускается отдельно и не требует Streamlit.

## Проверка

```powershell
.\.venv\Scripts\python.exe -m labs.machnev.euclidean_algorithm.headless_run 252 105
.\.venv\Scripts\python.exe -m pytest labs/machnev/euclidean_algorithm/tests -v
.\.venv\Scripts\python.exe -m pytest
```

Контрольный пример: `252 = 2*105 + 42`, `105 = 2*42 + 21`, `42 = 2*21 + 0`. Итог: НОД = 21, три итерации и три события `tick`. Проверьте вручную автоматический режим, паузу, сброс в середине, повторный запуск, неправильный ввод и изменение скорости в обоих интерфейсах.

## Сдача

Создайте ветку в своём форке, добавьте только свою лабораторную, затем оформите PR в основной репозиторий. Пример команд (выполнять из корня):

```powershell
git switch -c lab-euclidean-algorithm
git add labs/machnev/euclidean_algorithm labs/machnev/__init__.py
git diff --cached --stat
git commit -m "Add Euclidean algorithm CIAO visualizer"
git push -u origin lab-euclidean-algorithm
```

Не добавляйте `.venv`, кэш, видео и чужие лабораторные. Видео загрузите отдельным PR в [CIAO_DemoVideos](https://github.com/AlexSoulJk/CIAO_DemoVideos), соблюдая его актуальный README, ветку submissions и лимит 20 МБ. Для демонстрации: покажите запуск, 1 ручную итерацию, автоматический режим с паузой, НОД 21, сброс, неправильный ввод и веб-версию. Подпись к видео: «Визуализатор алгоритма Евклида на CIAO. Демонстрируются ручной и автоматический режимы, ввод данных, остановка, сброс и получение НОД в Tkinter и Streamlit.»
