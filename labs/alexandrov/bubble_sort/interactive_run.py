
"""Tkinter-запуск Bubble Sort через CIAO bindings."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.alexandrov.bubble_sort import (
    Sample,
    StartInput,
    build_sample,
)
from labs.alexandrov.bubble_sort.automatos import SortView
from labs.alexandrov.bubble_sort.ui import BubbleSortWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: Sample,
    window: BubbleSortWindow,
) -> TkConnection:
    """Создаёт UI-привязки для Bubble Sort."""

    connection = TkConnection(root, runtime, window)

    connection.bind_event(
        window.init_button,
        (sample.view, SortView.init_clicked),
        payload_source=FactoryPayloadSource(
            StartInput,
            window.read_start_input,
        ),
    )
    connection.bind_event(
        window.next_button,
        (sample.view, SortView.next_clicked),
    )
    connection.bind_event(
        window.reset_button,
        (sample.view, SortView.reset_clicked),
    )
    connection.bind_event(
        window.finish_button,
        (sample.view, SortView.finish_clicked),
    )

    connection.bind_command(
        (sample.view, SortView.render_data),
        window.render_data,
    )
    connection.bind_command(
        (sample.view, SortView.render_controls),
        window.render_controls,
    )
    connection.bind_command(
        (sample.view, SortView.render_status),
        window.render_status,
    )

    return connection


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO — Bubble Sort")
    root.columnconfigure(0, weight=1)

    window = BubbleSortWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, sample, window)
    root.mainloop()


if __name__ == "__main__":
    main()
