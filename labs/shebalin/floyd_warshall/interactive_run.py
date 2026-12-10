"""Подключение Tkinter к программе CIAO."""

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .automatos.view import FloydView
from .contracts import GraphInput
from .program import build_program
from .ui.window import FloydWindow


def connect(root: tk.Misc, window: FloydWindow) -> TkConnection:
    sample = build_program()
    link = TkConnection(root, Runtime(sample.program), window)
    link.bind_event(window.start_button, (sample.view, FloydView.start_clicked),
                    payload_source=FactoryPayloadSource(GraphInput, window.read_input))
    link.bind_event(window.step_button, (sample.view, FloydView.step_clicked))
    link.bind_event(window.reset_button, (sample.view, FloydView.reset_clicked))
    link.bind_command((sample.view, FloydView.paint), window.render)
    link.bind_command((sample.view, FloydView.busy), window.lock_actions)
    link.bind_command((sample.view, FloydView.clear), window.clear)
    return link


def main() -> None:
    root = tk.Tk()
    root.title("Флойд — Уоршелл · CIAO")
    root.geometry("990x620")
    root.minsize(890, 570)
    window = FloydWindow(root)
    window.pack(fill="both", expand=True)
    link = connect(root, window)
    try:
        root.mainloop()
    finally:
        link.dispose()


if __name__ == "__main__":
    main()
