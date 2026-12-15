from __future__ import annotations
import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from labs.zlodeev.pascal_triangle import Bounds, View, StartInput, build_sample
from labs.zlodeev.pascal_triangle.ui import Window

DEFAULT_DELAY_MS = 200


def _bind_window(root, runtime, sample, window: Window) -> TkConnection:
    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.start_button,
        (sample.bounds, Bounds.start),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (sample.view, View.frame_presented))
    connection.bind_command((sample.view, View.render_data), window.render_data)
    connection.bind_command((sample.view, View.render_controls), window.render_controls)
    connection.bind_command((sample.view, View.render_status), window.render_status)
    return connection


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)
    root = tk.Tk()
    root.title("CIAO — Треугольник Паскаля")
    root.columnconfigure(0, weight=1)
    window = Window(root)
    window.grid(row=0, column=0, sticky="nsew")
    _bind_window(root, runtime, sample, window)

    pace = tk.Frame(root)
    pace.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
    auto = tk.BooleanVar(value=True)
    delay = tk.IntVar(value=DEFAULT_DELAY_MS)
    tk.Checkbutton(pace, text="Авто", variable=auto).grid(row=0, column=0)
    tk.Label(pace, text="Задержка, мс:").grid(row=0, column=1)
    tk.Scale(pace, from_=50, to=1500, orient="horizontal", variable=delay,
             length=220).grid(row=0, column=2)

    def tick_frame() -> None:
        if not auto.get():
            return
        if runtime.snapshot(sample.view).state is not View.ready:
            runtime.send(sample.view, View.frame_presented)
            runtime.run()
        root.after(delay.get(), tick_frame)

    def on_auto_toggle(*_):
        if auto.get():
            root.after(delay.get(), tick_frame)

    auto.trace_add("write", on_auto_toggle)
    root.after(DEFAULT_DELAY_MS, tick_frame)

    root.mainloop()


if __name__ == "__main__":
    main()