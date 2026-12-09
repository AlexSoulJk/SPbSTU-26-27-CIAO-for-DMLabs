"""Запуск Tkinter-демо: python -m labs.abdullin.kruskal.interactive_run."""

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .._tkinter import dispose_connection
from .automatos.view import KruskalView
from .contracts import StartInput
from .program import build_program
from .ui.window import KruskalWindow


def main() -> None:
    root = tk.Tk()
    root.title("CIAO — Алгоритм Краскала")
    window = KruskalWindow(root)
    window.pack(fill="both", expand=True)

    def connect() -> TkConnection:
        sample = build_program()
        runtime = Runtime(sample.program)
        connection = TkConnection(root, runtime, window)
        connection.bind_event(
            window.start_button,
            (sample.view, KruskalView.start_clicked),
            payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
        )
        connection.bind_event(window.next_button, (sample.view, KruskalView.next_clicked))
        connection.bind_command((sample.view, KruskalView.render_graph), window.render_graph)
        connection.bind_command((sample.view, KruskalView.render_table), window.render_table)
        connection.bind_command((sample.view, KruskalView.render_controls), window.render_controls)
        return connection

    connection = connect()

    def reset() -> None:
        nonlocal connection
        dispose_connection(connection, window.start_button, window.next_button)
        connection = connect()
        window.reset()

    window.reset_button.configure(command=reset)
    root.mainloop()


if __name__ == "__main__":
    main()
