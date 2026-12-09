# BFS/DFS на CIAO

Один автомат Controller имеет стадии `initialize_marks`, `neighbors`, `check_neighbor`, `until`, затем ожидает View (`wait_view`) или команду пользователя (`paused`).

Две структуры данных используют общий список T: для BFS — очередь FIFO, для DFS — стек LIFO. Соседи просматриваются в порядке возрастания номера. Обход выполняется **только для компоненты достижимости начальной вершины**.

После каждого извлечения вершины передаётся `draw`, а View делает **два** `View.tick` — отображение очереди/стека и меток. GUI на `TkConnection` без обращения к контексту Runtime.

Запуск:
```
python -m labs.ivolin.graph_traversal.headless_run
python -m labs.ivolin.graph_traversal.interactive_run
```
