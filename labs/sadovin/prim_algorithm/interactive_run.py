"""Tkinter-запуск через CIAO UI bindings."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from . import Controller, Sample, StartInput, View, build_program
from .ui import Window


def bind_window(root: tk.Misc, runtime: Runtime, sample: Sample, window: Window) -> TkConnection:
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.init_button, (sample.controller, Controller.start), payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.next_button, (sample.view, View.tick))
    connection.bind_command((sample.view, View.show_graph), window.show_graph)
    connection.bind_command((sample.view, View.show_labels), window.show_labels)
    connection.bind_event(window.reset_button, (sample.view, View.reset))
    connection.bind_command((sample.view, View.show_reset), window.show_reset)
    connection.bind_event(window.end_button, (sample.view, View.run))
    return connection


def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    root = tk.Tk()
    root.title("CIAO — Алгоритм Прима")
    root.columnconfigure(0, weight=1)
    window = Window(root)
    window.grid(row=0, column=0, sticky="nsew")
    bind_window(root, runtime, sample, window)
    root.mainloop()


if __name__ == "__main__":
    main()
