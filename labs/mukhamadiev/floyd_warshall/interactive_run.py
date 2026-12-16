"""Запуск графического визуализатора через TkConnection."""

from __future__ import annotations
import tkinter as tk
from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from .automatos.view import FloydView
from .contracts import StartRequest
from .program import build_program
from .ui.window import FloydWarshallWindow


def main() -> None:
    root = tk.Tk()
    root.title("CIAO - алгоритм Флойда - Уоршелла")
    root.geometry("1080x760")
    root.minsize(1000, 700)

    window = FloydWarshallWindow(root)
    window.pack(fill="both", expand=True)

    sample = build_program()
    runtime = Runtime(sample.program)
    connection = TkConnection(root, runtime, window)

    connection.bind_event(
        window.start_button,
        (sample.view, FloydView.start_clicked),
        payload_source=FactoryPayloadSource(StartRequest, window.read_start_input),
    )
    connection.bind_event(window.next_button, (sample.view, FloydView.step_clicked))
    connection.bind_event(window.reset_button, (sample.view, FloydView.reset_clicked))
    connection.bind_command((sample.view, FloydView.render_frame), window.render_frame)
    connection.bind_command((sample.view, FloydView.render_controls), window.render_controls)

    try:
        root.mainloop()
    finally:
        connection.dispose()


if __name__ == "__main__":
    main()
