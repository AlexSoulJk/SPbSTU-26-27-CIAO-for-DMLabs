from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .automatos import TupleIndexView
from .contracts import StartPayload
from .program import TupleIndexSample, build_program
from .ui import TupleIndexWindow

def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: TupleIndexSample,
    window: TupleIndexWindow,
) -> TkConnection:
    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.start_btn,
        (sample.view, TupleIndexView.start_clicked),
        payload_source=FactoryPayloadSource(StartPayload, window.read_start_input),
    )
    connection.bind_event(window.step_btn, (sample.view, TupleIndexView.step_clicked))
    connection.bind_command((sample.view, TupleIndexView.show_result), window.show_result)
    connection.bind_command((sample.view, TupleIndexView.show_status), window.show_status)
    return connection

def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("Вычисление числа по кортежу")
    root.columnconfigure(0, weight=1)
    window = TupleIndexWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, sample, window)

    def trigger_step() -> None:
        window.step_btn.state(["!disabled"])
        try:
            window.step_btn.invoke()
        finally:
            if window._is_running and not window._auto_running:
                window.step_btn.state(["disabled"])

    window.set_step_callback(trigger_step)
    root.mainloop()

if __name__ == "__main__":
    main()