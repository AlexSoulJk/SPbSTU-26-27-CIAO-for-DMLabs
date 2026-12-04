from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.bayandin.kruskal import GraphData, KruskalApp, KruskalView, build_program
from labs.bayandin.kruskal.ui import KruskalWindow


def bind_ui(root: tk.Misc, rt: Runtime, app: KruskalApp, win: KruskalWindow) -> TkConnection:
    """Связывает события виджетов Tkinter с командами View-автомата через TkConnection."""
    conn = TkConnection(root, rt, win)
    conn.bind_event(
        win.btn_start,
        (app.view, KruskalView.on_start_btn),
        payload_source=FactoryPayloadSource(GraphData, win.read_graph),
    )
    conn.bind_event(win.btn_next, (app.view, KruskalView.on_next_btn))
    conn.bind_event(win.btn_reset, (app.view, KruskalView.on_reset_btn))
    conn.bind_event(win.btn_finish, (app.view, KruskalView.on_finish_btn))
    conn.bind_command((app.view, KruskalView.show_data), win.show_data)
    conn.bind_command((app.view, KruskalView.show_btns), win.show_btns)
    conn.bind_command((app.view, KruskalView.show_status), win.show_status)
    return conn


def main() -> None:
    app = build_program()
    rt = Runtime(app.program)

    root = tk.Tk()
    root.title("CIAO — Алгоритм Краскала")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    win = KruskalWindow(root)
    win.grid(row=0, column=0, sticky="nsew")

    bind_ui(root, rt, app, win)
    root.mainloop()


if __name__ == "__main__":
    main()