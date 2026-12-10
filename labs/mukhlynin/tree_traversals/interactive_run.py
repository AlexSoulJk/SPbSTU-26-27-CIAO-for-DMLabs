"""Запуск GUI: python -m labs.mukhlynin.tree_traversals.interactive_run."""

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .._tkinter import dispose_connection
from .automatos.view import TraversalView
from .contracts import StartInput
from .program import build_program
from .ui.window import TraversalWindow


def main() -> None:
    root = tk.Tk()
    root.title("CIAO — обходы бинарного дерева")
    window = TraversalWindow(root)
    window.pack(fill="both", expand=True)

    def connect() -> TkConnection:
        sample = build_program()
        runtime = Runtime(sample.program)
        connection = TkConnection(root, runtime, window)
        connection.bind_event(
            window.start_button,
            (sample.view, TraversalView.start_clicked),
            payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
        )
        connection.bind_event(window.next_button, (sample.view, TraversalView.next_clicked))
        connection.bind_command((sample.view, TraversalView.render_tree), window.render_tree)
        connection.bind_command((sample.view, TraversalView.render_stack), window.render_stack)
        connection.bind_command((sample.view, TraversalView.render_output), window.render_output)
        connection.bind_command((sample.view, TraversalView.render_controls), window.render_controls)
        connection.bind_command((sample.view, TraversalView.render_status), window.render_status)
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
