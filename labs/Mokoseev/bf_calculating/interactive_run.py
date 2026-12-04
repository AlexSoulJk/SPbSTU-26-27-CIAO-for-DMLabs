from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.Mokoseev.bf_calculating import BfCalcView, Sample, StartInput, build_sample
from labs.Mokoseev.bf_calculating.ui import BfCalcWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: Sample,
    window: BfCalcWindow,
) -> TkConnection:

    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.init_button,
        (sample.view, BfCalcView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (sample.view, BfCalcView.next_clicked))
    connection.bind_event(window.reset_button, (sample.view, BfCalcView.reset_clicked))
    connection.bind_event(
        window.finish_button, (sample.view, BfCalcView.finish_clicked)
    )
    connection.bind_command((sample.view, BfCalcView.render_data), window.render_data)
    connection.bind_command(
        (sample.view, BfCalcView.render_controls), window.render_controls
    )
    connection.bind_command(
        (sample.view, BfCalcView.render_status), window.render_status
    )
    return connection


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("вычисление бф")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = BfCalcWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, sample, window)
    root.mainloop()


if __name__ == "__main__":
    main()
