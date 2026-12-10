"""Запуск GUI: python -m labs.mukhlynin.floyd_warshall.interactive_run."""

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .._tkinter import dispose_connection
from .automatos.view import FloydView
from .contracts import StartInput
from .program import build_program
from .ui.window import FloydWindow


def main() -> None:
    root = tk.Tk()
    root.title("CIAO — алгоритм Флойда — Уоршелла")
    window = FloydWindow(root)
    window.pack(fill="both", expand=True)

    def connect() -> TkConnection:
        sample = build_program()
        runtime = Runtime(sample.program)
        connection = TkConnection(root, runtime, window)
        connection.bind_event(
            window.start_button,
            (sample.view, FloydView.start_clicked),
            payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
        )
        connection.bind_event(window.next_button, (sample.view, FloydView.next_clicked))
        connection.bind_event(window.auto_button, (sample.view, FloydView.auto_clicked))
        connection.bind_command((sample.view, FloydView.render_distances), window.render_distances)
        connection.bind_command((sample.view, FloydView.render_predecessors), window.render_predecessors)
        connection.bind_command((sample.view, FloydView.render_controls), window.render_controls)
        connection.bind_command((sample.view, FloydView.render_status), window.render_status)
        return connection

    connection = connect()

    def reset() -> None:
        nonlocal connection
        dispose_connection(connection, window.start_button, window.next_button, window.auto_button)
        connection = connect()
        window.reset()

    window.reset_button.configure(command=reset)
    root.mainloop()


if __name__ == "__main__":
    main()
