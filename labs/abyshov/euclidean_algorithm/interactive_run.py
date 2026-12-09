"""Точка запуска Tkinter через официальный адаптер TkConnection."""
from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from labs.abyshov.euclidean_algorithm.automatos import View
from labs.abyshov.euclidean_algorithm.contracts import StartInput
from labs.abyshov.euclidean_algorithm.program import build_program
from labs.abyshov.euclidean_algorithm.ui import Window


def main() -> None:
    lab = build_program()
    runtime = Runtime(lab.program)
    root = tk.Tk()
    root.title(Window.TITLE)
    root.geometry("900x620")
    root.minsize(720, 500)
    window = Window(root)
    window.pack(fill="both", expand=True)
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.start_button, (lab.view, View.start_clicked),
                          payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.next_button, (lab.view, View.next_clicked))
    connection.bind_command((lab.view, View.render_data), window.render_data)
    connection.bind_command((lab.view, View.render_controls), window.render_controls)
    try:
        root.mainloop()
    finally:
        connection.dispose()


if __name__ == "__main__":
    main()
