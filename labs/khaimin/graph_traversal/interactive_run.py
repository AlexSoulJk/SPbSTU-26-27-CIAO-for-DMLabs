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
    root.title("CIAO — Обходы графов (BFS / DFS)")
    window = TraversalWindow(root)
    window.pack(fill="both", expand=True)

    def connect() -> TkConnection:
        sample = build_program()
        runtime = Runtime(sample.program)
        connection = TkConnection(root, runtime, window, max_steps=100_000)
        connection.bind_event(
            window.start_button,
            (sample.view, TraversalView.start_clicked),
            payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
        )
        connection.bind_event(window.next_button, (sample.view, TraversalView.next_clicked))
        connection.bind_event(window.auto_button, (sample.view, TraversalView.auto_clicked))
        connection.bind_command((sample.view, TraversalView.render_graph), window.render_graph)
        connection.bind_command((sample.view, TraversalView.render_buffer), window.render_buffer)
        connection.bind_command((sample.view, TraversalView.render_marks), window.render_marks)
        connection.bind_command((sample.view, TraversalView.render_controls), window.render_controls)
        connection.bind_command((sample.view, TraversalView.render_status), window.render_status)
        connection.bind_command((sample.view, TraversalView.render_ticks), window.render_ticks)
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
