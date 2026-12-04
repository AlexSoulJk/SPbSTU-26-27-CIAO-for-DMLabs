from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.Mokoseev.heap_increase import HeapView, Sample, StartInput, build_sample
from labs.Mokoseev.heap_increase.ui import MaxHeapWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: Sample,
    window: MaxHeapWindow,
) -> TkConnection:

    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.init_button,
        (sample.view, HeapView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (sample.view, HeapView.next_clicked))
    connection.bind_event(window.reset_button, (sample.view, HeapView.reset_clicked))
    connection.bind_event(window.finish_button, (sample.view, HeapView.finish_clicked))
    connection.bind_command((sample.view, HeapView.render_data), window.render_data)
    connection.bind_command(
        (sample.view, HeapView.render_controls), window.render_controls
    )
    connection.bind_command(
        (sample.view, HeapView.render_status), window.render_status
    )
    return connection


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO — увеличение ключа в max-куче")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = MaxHeapWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, sample, window)
    root.mainloop()


if __name__ == "__main__":
    main()
