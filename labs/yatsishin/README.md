# Лабораторные работы Яцишина Никиты

- `independent_set` — 10.5.1. Независимое множество
- `stable_matching` — 8.3.4. Устойчивые паросочетания

Оба визуализатора используют CIAO и Tkinter. Установка и запуск выполняются из корня репозитория в PowerShell. Нужен Python 3.12 с поддержкой Tcl/Tk.

## Установка

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m pip install -r labs/yatsishin/requirements.txt
```

## Запуск

```powershell
# 10.5.1. Независимое множество
.\.venv\Scripts\python.exe -m labs.yatsishin.independent_set.interactive_run

# 8.3.4. Устойчивые паросочетания
.\.venv\Scripts\python.exe -m labs.yatsishin.stable_matching.interactive_run
```

В независимом множестве введите число вершин и список рёбер, по одному ребру на строку. В паросочетаниях введите два блока предпочтений, разделённых пустой строкой.

Для просмотра примера нажмите «Загрузить пример», затем «Старт» и «Следующий шаг». Кнопка «Сброс» сохраняет введённые данные и возвращает к редактированию.