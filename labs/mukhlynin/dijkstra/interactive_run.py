"""Запуск Tkinter-демо: python -m labs.mukhlynin.dijkstra.interactive_run."""

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .._tkinter import dispose_connection
from .automatos.view import DijkstraView
from .contracts import StartInput
from .program import build_program
from .ui.window import DijkstraWindow


def main() -> None:
    root = tk.Tk()
    root.title("CIAO — алгоритм Дейкстры")
    window = DijkstraWindow(root)
    window.pack(fill="both", expand=True)

    def connect() -> TkConnection:
        sample = build_program()
        runtime = Runtime(sample.program)
        connection = TkConnection(root, runtime, window)
        connection.bind_event(
            window.start_button,
            (sample.view, DijkstraView.start_clicked),
            payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
        )
        connection.bind_event(window.next_button, (sample.view, DijkstraView.next_clicked))
        connection.bind_command((sample.view, DijkstraView.render_graph), window.render_graph)
        connection.bind_command((sample.view, DijkstraView.render_table), window.render_table)
        connection.bind_command((sample.view, DijkstraView.render_controls), window.render_controls)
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
