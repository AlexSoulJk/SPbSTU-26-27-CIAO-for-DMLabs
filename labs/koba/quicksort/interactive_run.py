"""Tkinter-запуск лабораторной «Быстрая сортировка» через CIAO bindings."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from quicksort import (
        QuicksortProgram,
        QuicksortView,
        StartInput,
        build_program,
    )
    from quicksort.ui import QuicksortWindow
else:
    from . import (
        QuicksortProgram,
        QuicksortView,
        StartInput,
        build_program,
    )
    from .ui import QuicksortWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    lab: QuicksortProgram,
    window: QuicksortWindow,
) -> TkConnection:
    connection = TkConnection(root, runtime, window, max_steps=100_000)
    view = lab.view
    connection.bind_event(
        window.init_button,
        (view, QuicksortView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (view, QuicksortView.next_clicked))
    connection.bind_event(window.reset_button, (view, QuicksortView.reset_clicked))
    connection.bind_event(window.finish_button, (view, QuicksortView.finish_clicked))
    connection.bind_command((view, QuicksortView.render_data), window.render_data)
    connection.bind_command(
        (view, QuicksortView.render_controls), window.render_controls
    )
    connection.bind_command((view, QuicksortView.render_status), window.render_status)
    return connection


def main() -> None:
    lab = build_program()
    runtime = Runtime(lab.program)

    root = tk.Tk()
    root.title("CIAO — Быстрая сортировка (Quicksort)")
    root.columnconfigure(0, weight=1)
    window = QuicksortWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, lab, window)
    root.mainloop()


if __name__ == "__main__":
    main()
