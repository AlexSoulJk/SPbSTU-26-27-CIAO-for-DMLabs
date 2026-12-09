"""Tkinter-запуск обхода графа через bindings CIAO."""

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .automatos.view import TraversalView
from .contracts import StartInput
from .program import build_program
from .ui.window import TraversalWindow


def bind_window(root: tk.Misc, window: TraversalWindow) -> TkConnection:
    sample = build_program()
    connection = TkConnection(root, Runtime(sample.program), window)
    connection.bind_event(
        window.start_button,
        (sample.view, TraversalView.start_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.step_button, (sample.view, TraversalView.step_clicked))
    connection.bind_event(window.reset_button, (sample.view, TraversalView.reset_clicked))
    connection.bind_command((sample.view, TraversalView.render_graph), window.render_graph)
    connection.bind_command((sample.view, TraversalView.render_frontier), window.render_frontier)
    connection.bind_command((sample.view, TraversalView.render_marks), window.render_marks)
    connection.bind_command((sample.view, TraversalView.render_controls), window.render_controls)
    connection.bind_command((sample.view, TraversalView.clear_window), window.clear)
    return connection


def main() -> None:
    root = tk.Tk()
    root.title("CIAO — обход графа")
    root.geometry("980x690")
    root.minsize(840, 620)
    window = TraversalWindow(root)
    window.pack(fill="both", expand=True)
    connection = bind_window(root, window)

    def close() -> None:
        window.stop_auto()
        connection.dispose()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()


if __name__ == "__main__":
    main()
