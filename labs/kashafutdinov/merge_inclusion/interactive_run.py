"""Tkinter-запуск лабораторной «Слияние: включение» через CIAO bindings."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.kashafutdinov.merge_inclusion import (
    InclusionProgram,
    InclusionView,
    StartInput,
    build_program,
)
from labs.kashafutdinov.merge_inclusion.ui import InclusionWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    lab: InclusionProgram,
    window: InclusionWindow,
) -> TkConnection:
    connection = TkConnection(root, runtime, window, max_steps=100_000)
    view = lab.view
    connection.bind_event(
        window.init_button,
        (view, InclusionView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (view, InclusionView.next_clicked))
    connection.bind_event(window.reset_button, (view, InclusionView.reset_clicked))
    connection.bind_event(window.finish_button, (view, InclusionView.finish_clicked))
    connection.bind_command((view, InclusionView.render_data), window.render_data)
    connection.bind_command(
        (view, InclusionView.render_controls), window.render_controls
    )
    connection.bind_command((view, InclusionView.render_status), window.render_status)
    return connection


def main() -> None:
    lab = build_program()
    runtime = Runtime(lab.program)

    root = tk.Tk()
    root.title("CIAO — Слияние: включение (A ⊆ B)")
    root.columnconfigure(0, weight=1)
    window = InclusionWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, lab, window)
    root.mainloop()


if __name__ == "__main__":
    main()
