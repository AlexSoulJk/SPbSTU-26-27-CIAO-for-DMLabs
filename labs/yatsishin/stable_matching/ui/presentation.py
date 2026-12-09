from matplotlib.figure import Figure


def present(frame):
    prefs = frame.prefs
    n = len(prefs.men)
    fig = Figure(figsize=(6, max(3, 0.26 * n)), layout="constrained")
    ax = fig.subplots()
    for m, w in enumerate(frame.partners):
        if w >= 0:
            ax.plot((0, 1), (m, w), color="#416a85", linewidth=2)
    if frame.man >= 0:
        ax.plot((0, 1), (frame.man, frame.woman), color="#b76a04", linestyle="--")
    for x, names in enumerate((prefs.men, prefs.women)):
        for i, name in enumerate(names):
            current = i == (frame.man if x == 0 else frame.woman)
            ax.text(x, i, name, ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.25", facecolor="#ffda80" if current else "white",
                              edgecolor="#456477"))
    ax.set(xlim=(-0.45, 1.45), ylim=(n - 0.35, -0.65))
    ax.axis("off")
    rows = []
    for i, m in enumerate(prefs.men):
        order = " ".join(prefs.women[w] for w in prefs.order[i])
        ranked = sorted(range(n), key=prefs.ranks[i].__getitem__, reverse=True)
        other = " ".join(prefs.men[j] for j in ranked)
        w = frame.partners[i]
        rows.append((m, order, prefs.women[i], other, frame.proposed[i],
                     prefs.women[w] if w >= 0 else "—"))
    return frame.status, fig, ("Жених", "Предпочтения М", "Невеста", "Предпочтения Ж",
                               "Предложений жениха", "Партнёрша жениха"), rows
