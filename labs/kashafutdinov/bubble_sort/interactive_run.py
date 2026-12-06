"""Tkinter-запуск лабораторной «Сортировка пузырьком» через CIAO bindings."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.kashafutdinov.bubble_sort import (
    BubbleSortProgram,
    BubbleView,
    StartInput,
    build_program,
)
from labs.kashafutdinov.bubble_sort.ui import BubbleSortWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    lab: BubbleSortProgram,
    window: BubbleSortWindow,
) -> TkConnection:
    connection = TkConnection(root, runtime, window, max_steps=100_000)
    view = lab.view
    connection.bind_event(
        window.init_button,
        (view, BubbleView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (view, BubbleView.next_clicked))
    connection.bind_event(window.reset_button, (view, BubbleView.reset_clicked))
    connection.bind_event(window.finish_button, (view, BubbleView.finish_clicked))
    connection.bind_command((view, BubbleView.render_data), window.render_data)
    connection.bind_command((view, BubbleView.render_controls), window.render_controls)
    connection.bind_command((view, BubbleView.render_status), window.render_status)
    return connection


def main() -> None:
    lab = build_program()
    runtime = Runtime(lab.program)

    root = tk.Tk()
    root.title("CIAO — Сортировка пузырьком")
    root.columnconfigure(0, weight=1)
    window = BubbleSortWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, lab, window)
    root.mainloop()


if __name__ == "__main__":
    main()
