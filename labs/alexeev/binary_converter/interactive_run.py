from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .automatos import BinaryView
from .contracts import StartPayload
from .program import BinarySample, build_program
from .ui import BinaryVisualizerWindow

def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: BinarySample,
    window: BinaryVisualizerWindow,
) -> TkConnection:
    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.start_btn,
        (sample.view, BinaryView.start_clicked),
        payload_source=FactoryPayloadSource(StartPayload, window.read_start_input),
    )
    connection.bind_command((sample.view, BinaryView.show_digit), window.show_digit)
    connection.bind_command((sample.view, BinaryView.show_result), window.show_result)
    connection.bind_command((sample.view, BinaryView.show_status), window.show_status)
    connection.bind_event(window.step_btn, (sample.view, BinaryView.step_clicked))
    return connection

def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("Построение двоичного кода")
    root.columnconfigure(0, weight=1)
    window = BinaryVisualizerWindow(root)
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