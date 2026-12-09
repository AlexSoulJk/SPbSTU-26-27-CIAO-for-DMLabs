"""Подключает окно Прима к Controller и View через TkConnection."""

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .automatos.view import View
from .contracts import StartInput
from .program import PrimProgram, build_program
from .ui.window import PrimWindow


def bind_window(root: tk.Misc, runtime: Runtime, sample: PrimProgram, window: PrimWindow) -> TkConnection:
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.start_button, (sample.view, View.start_clicked),
                          payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.advance_button, (sample.view, View.advance_clicked))
    connection.bind_event(window.reset_button, (sample.view, View.reset_clicked))
    connection.bind_command((sample.view, View.busy), window.show_busy)
    connection.bind_command((sample.view, View.show_graph), window.render_graph)
    connection.bind_command((sample.view, View.show_labels), window.render_labels)
    connection.bind_command((sample.view, View.clear_window), window.clear_display)
    return connection


def main() -> None:
    root = tk.Tk()
    root.title("CIAO — алгоритм Прима")
    root.geometry("1080x705")
    root.minsize(890, 600)
    sample = build_program()
    runtime = Runtime(sample.program)
    window = PrimWindow(root)
    window.pack(fill="both", expand=True)
    with bind_window(root, runtime, sample, window):
        root.mainloop()


if __name__ == "__main__":
    main()
