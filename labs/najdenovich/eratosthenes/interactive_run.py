"""Tkinter-запуск визуализатора решета Эратосфена."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.najdenovich.eratosthenes.automatos import View
from labs.najdenovich.eratosthenes.contracts import StartInput
from labs.najdenovich.eratosthenes.program import build_program
from labs.najdenovich.eratosthenes.ui import EratosthenesApp


def _bind_window(root: tk.Misc, runtime: Runtime, view, window: EratosthenesApp) -> TkConnection:
    connection = TkConnection(root, runtime, window)

    connection.bind_event(window.btn_start_step, (view, View.start_step_clicked), payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.btn_start_auto, (view, View.start_auto_clicked), payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.btn_step, (view, View.step_clicked))
    connection.bind_event(window.btn_reset, (view, View.reset_clicked))

    connection.bind_command((view, View.render_data), window.render_data)
    connection.bind_command((view, View.render_controls), window.render_controls)
    connection.bind_command((view, View.render_status), window.render_status)
    return connection


def main() -> None:
    program, _controller, view = build_program()
    runtime = Runtime(program)

    root = tk.Tk()
    root.title("CIAO: Решето Эратосфена")
    window = EratosthenesApp(root)
    window.pack(fill="both", expand=True)
    _bind_window(root, runtime, view, window)
    root.mainloop()


if __name__ == "__main__":
    main()