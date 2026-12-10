"""Tkinter-запуск лабораторной «Слияние: объединение» через CIAO bindings."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.fichenko.merge_union import MergeView, Sample, StartInput, build_sample
from labs.fichenko.merge_union.ui import MergeWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: Sample,
    window: MergeWindow,
) -> TkConnection:
    """Создаёт все UI-привязки одной конфигурации запуска."""

    connection = TkConnection(root, runtime, window)
    view = sample.view
    connection.bind_event(
        window.init_button,
        (view, MergeView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (view, MergeView.next_clicked))
    connection.bind_command((view, MergeView.render_data), window.render_data)
    connection.bind_command(
        (view, MergeView.render_controls), window.render_controls
    )
    connection.bind_command((view, MergeView.render_status), window.render_status)
    return connection


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO — слияние: объединение")
    root.columnconfigure(0, weight=1)
    window = MergeWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, sample, window)
    root.mainloop()


if __name__ == "__main__":
    main()
