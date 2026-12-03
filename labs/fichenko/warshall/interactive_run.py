"""Tkinter-запуск лабораторной «Алгоритм Уоршалла» через CIAO bindings."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.fichenko.warshall import Sample, StartInput, WarshallView, build_sample
from labs.fichenko.warshall.ui import WarshallWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: Sample,
    window: WarshallWindow,
) -> TkConnection:
    """Создаёт все UI-привязки одной конфигурации запуска."""

    connection = TkConnection(root, runtime, window)
    view = sample.view
    connection.bind_event(
        window.init_button,
        (view, WarshallView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (view, WarshallView.next_clicked))
    connection.bind_command((view, WarshallView.render_data), window.render_data)
    connection.bind_command(
        (view, WarshallView.render_controls), window.render_controls
    )
    connection.bind_command((view, WarshallView.render_status), window.render_status)
    return connection


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO — алгоритм Уоршалла")
    root.columnconfigure(0, weight=1)
    window = WarshallWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, sample, window)
    root.mainloop()


if __name__ == "__main__":
    main()
