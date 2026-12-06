"""Tkinter-запуск лабораторной «Слияние: объединение» через CIAO bindings."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.kashafutdinov.merge_union import (
    StartInput,
    UnionProgram,
    UnionView,
    build_program,
)
from labs.kashafutdinov.merge_union.ui import UnionWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    lab: UnionProgram,
    window: UnionWindow,
) -> TkConnection:
    connection = TkConnection(root, runtime, window, max_steps=100_000)
    view = lab.view
    connection.bind_event(
        window.init_button,
        (view, UnionView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (view, UnionView.next_clicked))
    connection.bind_event(window.reset_button, (view, UnionView.reset_clicked))
    connection.bind_event(window.finish_button, (view, UnionView.finish_clicked))
    connection.bind_command((view, UnionView.render_data), window.render_data)
    connection.bind_command((view, UnionView.render_controls), window.render_controls)
    connection.bind_command((view, UnionView.render_status), window.render_status)
    return connection


def main() -> None:
    lab = build_program()
    runtime = Runtime(lab.program)

    root = tk.Tk()
    root.title("CIAO — Слияние: объединение (C = A ∪ B)")
    root.columnconfigure(0, weight=1)
    window = UnionWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, lab, window)
    root.mainloop()


if __name__ == "__main__":
    main()
