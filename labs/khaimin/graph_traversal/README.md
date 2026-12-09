# Обходы графов (BFS и DFS)

Визуализатор общего алгоритма обхода графа по спискам смежности на фреймворке CIAO. Поддерживаются поиск в ширину (очередь FIFO) и поиск в глубину (стек LIFO) через единый массив `T[l..r−1]` с индексами `l` и `r`.

Запуск графического интерфейса (Tkinter) из корня репозитория:

```powershell
python -m labs.khaimin.graph_traversal.interactive_run
```

Запуск веб-версии (Streamlit):

```powershell
streamlit run labs/khaimin/graph_traversal/web_run.py
```

Запуск без GUI:

```powershell
python -m labs.khaimin.graph_traversal.headless_run
```
