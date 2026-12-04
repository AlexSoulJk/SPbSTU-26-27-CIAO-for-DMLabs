from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.Mokoseev.max_independent_set import MaxSetView, Sample, StartInput, build_sample
from labs.Mokoseev.max_independent_set.ui import MaxSetWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: Sample,
    window: MaxSetWindow,
) -> TkConnection:

    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.init_button,
        (sample.view, MaxSetView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (sample.view, MaxSetView.next_clicked))
    connection.bind_event(window.reset_button, (sample.view, MaxSetView.reset_clicked))
    connection.bind_event(window.finish_button, (sample.view, MaxSetView.finish_clicked))
    connection.bind_command((sample.view, MaxSetView.render_data), window.render_data)
    connection.bind_command(
        (sample.view, MaxSetView.render_controls), window.render_controls
    )
    connection.bind_command(
        (sample.view, MaxSetView.render_status), window.render_status
    )
    return connection


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO — максимальное независимое множество")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = MaxSetWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, sample, window)
    root.mainloop()


if __name__ == "__main__":
    main()
