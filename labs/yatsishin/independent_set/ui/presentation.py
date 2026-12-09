from math import cos, sin, tau

from matplotlib.figure import Figure


def present(frame):
    n = len(frame.live)
    points = [(cos(tau * i / n), sin(tau * i / n)) for i in range(n)]
    fig = Figure(figsize=(6, 3.8), layout="constrained")
    ax = fig.subplots()
    for i, (x, y) in enumerate(points):
        for j in range(i):
            if frame.graph.adj[i][j]:
                active = frame.live[i] and frame.live[j]
                ax.plot((x, points[j][0]), (y, points[j][1]),
                        color="#677783" if active else "#c1c6ca",
                        linestyle="-" if active else "--", zorder=1)
    for i, (x, y) in enumerate(points):
        color = "white" if frame.live[i] else "#e2e4e6"
        if frame.phase == 1 and frame.live[i] and frame.graph.adj[frame.vertex][i]:
            color = "#ffda80"
        if i in frame.chosen:
            color = "#94c9ef"
        size = 440 if n <= 16 else 260
        ax.scatter(x, y, s=size, color=color, edgecolor="#284456",
                   linewidth=3 if frame.phase == 1 and i == frame.vertex else 1, zorder=2)
        ax.text(x, y, str(i + 1), ha="center", va="center", zorder=3)
    ax.set(xlim=(-1.2, 1.2), ylim=(-1.2, 1.2), aspect="equal")
    ax.axis("off")
    result = ", ".join(str(i + 1) for i in frame.chosen)
    statuses = ("Исходный граф.", f"Выбрана вершина {frame.vertex + 1}. Жёлтым выделены её соседи.",
                f"Удалена замкнутая окрестность вершины {frame.vertex + 1}.",
                f"Готово. Независимое множество: {{{result}}}.")
    rows = [(i+1, str(frame.degrees[i]) if frame.live[i] else "—",
             "да" if i in frame.chosen else "—") for i in range(n)]
    return statuses[frame.phase], fig, ("Вершина", "Степень", "В множестве"), rows
