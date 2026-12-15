from __future__ import annotations
import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from labs.zlodeev.sort_tree_insert import Controller, View, StartInput, build_sample
from labs.zlodeev.sort_tree_insert.contracts import ControlsPresentation
from labs.zlodeev.sort_tree_insert.ui import Window

DEFAULT_DELAY_MS = 200
DONE_CONTROLS = ControlsPresentation(False, False, False, False, False, False)


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)
    root = tk.Tk()
    root.title("CIAO — Вставка в дерево сортировки")
    root.columnconfigure(0, weight=1)
    window = Window(root)
    window.grid(row=0, column=0, sticky="nsew")

    runtime_bind = None
    from ciao.visualization.tkinter_connection import TkConnection
    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.start_button,
        (sample.controller, Controller.start),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_command((sample.view, View.render_data), window.render_data)
    connection.bind_command((sample.view, View.render_controls), window.render_controls)
    connection.bind_command((sample.view, View.render_status), window.render_status)
    runtime_bind = connection

    pace = tk.Frame(root)
    pace.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
    auto = tk.BooleanVar(value=True)
    delay = tk.IntVar(value=DEFAULT_DELAY_MS)
    tk.Checkbutton(pace, text="Авто", variable=auto).grid(row=0, column=0)
    tk.Label(pace, text="Задержка, мс:").grid(row=0, column=1)
    tk.Scale(pace, from_=50, to=1500, orient="horizontal", variable=delay,
             length=220).grid(row=0, column=2)

    def can_step() -> bool:
        return (runtime.snapshot(sample.controller).state is not Controller.finish
                and runtime.snapshot(sample.view).state is not View.wait)

    def step() -> None:
        if can_step():
            runtime.send(sample.view, View.frame_presented)
            runtime.run()
        if runtime.snapshot(sample.controller).state is Controller.finish:
            window.render_controls(DONE_CONTROLS)

    def tick_frame() -> None:
        if not auto.get():
            return
        if runtime.snapshot(sample.controller).state is Controller.finish:
            return
        step()
        root.after(delay.get(), tick_frame)

    def on_auto_toggle(*_):
        if auto.get():
            root.after(delay.get(), tick_frame)

    window.next_button.configure(command=step)
    auto.trace_add("write", on_auto_toggle)
    root.after(DEFAULT_DELAY_MS, tick_frame)

    root.mainloop()


if __name__ == "__main__":
    main()