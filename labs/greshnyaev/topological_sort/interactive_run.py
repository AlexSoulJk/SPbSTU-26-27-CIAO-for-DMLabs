"""Запуск Tkinter-демо топологической сортировки."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.greshnyaev.topological_sort import Sample, StartInput, build_sample
from labs.greshnyaev.topological_sort.automatos import TopologicalView
from labs.greshnyaev.topological_sort.ui import TopologicalSortWindow


def bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: Sample,
    window: TopologicalSortWindow,
) -> TkConnection:
    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.start_button,
        (sample.view, TopologicalView.start_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (sample.view, TopologicalView.next_clicked))
    connection.bind_event(window.reset_button, (sample.view, TopologicalView.reset_clicked))
    connection.bind_event(window.finish_button, (sample.view, TopologicalView.finish_clicked))
    connection.bind_command((sample.view, TopologicalView.render_data), window.render_data)
    connection.bind_command(
        (sample.view, TopologicalView.render_controls),
        window.render_controls,
    )
    connection.bind_command(
        (sample.view, TopologicalView.render_status),
        window.render_status,
    )
    return connection


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO · Топологическая сортировка")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = TopologicalSortWindow(root)
    window.grid(row=0, column=0, sticky="nsew")
    root.minsize(900, 700)
    root.update_idletasks()
    width = min(1080, max(960, root.winfo_reqwidth()))
    height = min(860, max(720, root.winfo_reqheight()))
    root.geometry(f"{width}x{height}+60+30")

    root._ciao_connection = bind_window(root, runtime, sample, window)  # type: ignore[attr-defined]
    root.mainloop()


if __name__ == "__main__":
    main()


__all__ = ["bind_window", "main"]
