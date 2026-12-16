"""Запуск интерактивного окна tree_insert через CIAO TkConnection."""

from __future__ import annotations
import tkinter as tk
from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from .automatos import TreeView
from .contracts import StartRequest
from .program import build_sample
from .ui import TreeWindow


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO - вставка в бинарное дерево поиска")
    root.minsize(860, 620)

    window = TreeWindow(root)
    window.pack(fill="both", expand=True)

    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.start_button,
        (sample.view, TreeView.start_clicked),
        payload_source=FactoryPayloadSource(StartRequest, window.read_start_request),
    )
    connection.bind_event(
        window.step_button,
        (sample.view, TreeView.step_clicked),
    )
    connection.bind_event(
        window.reset_button,
        (sample.view, TreeView.reset_clicked),
    )
    connection.bind_command(
        (sample.view, TreeView.display_frame),
        window.show_frame,
    )
    connection.bind_command(
        (sample.view, TreeView.display_controls),
        window.render_controls,
    )

    try:
        root.mainloop()
    finally:
        connection.dispose()


if __name__ == "__main__":
    main()
