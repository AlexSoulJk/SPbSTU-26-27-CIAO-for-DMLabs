# Транзитивная редукция ориентированного графа

Визуализатор четырёхфазного алгоритма построения транзитивной редукции ориентированного ациклического графа на фреймворке CIAO: копирование матрицы смежности `A → C`, транзитивное замыкание по Уоршеллу `C`, булево произведение `Alt = A · C` (пути длины не менее двух дуг) и построение матрицы редукции `R = A ∧ ¬Alt`.

Запуск графического интерфейса (Tkinter) из корня репозитория:

```powershell
python -m labs.khaimin.transitive_reduction.interactive_run
```

Запуск веб-версии (Streamlit):

```powershell
streamlit run labs/khaimin/transitive_reduction/web_run.py
```

Запуск без GUI:

```powershell
python -m labs.khaimin.transitive_reduction.headless_run
```
