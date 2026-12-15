from __future__ import annotations
import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import Runtime
from ciao.visualization.tkinter_connection import TkConnection
from labs.zlodeev.construct_euler_cycle import Controller, View, build_sample
from labs.zlodeev.construct_euler_cycle.contracts import ControlsPresentation
from labs.zlodeev.construct_euler_cycle.ui import Window

DEFAULT_DELAY_MS = 200
DONE_CONTROLS = ControlsPresentation(True, True, False, False, False, False)


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)
    root = tk.Tk()
    root.title("CIAO — Эйлеров цикл")
    root.columnconfigure(0, weight=1)
    window = Window(root)
    window.grid(row=0, column=0, sticky="nsew")

    connection = TkConnection(root, runtime, window)
    connection.bind_command((sample.view, View.render_data), window.render_data)
    connection.bind_command((sample.view, View.render_controls), window.render_controls)
    connection.bind_command((sample.view, View.render_status), window.render_status)

    pace = tk.Frame(root)
    pace.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
    auto = tk.BooleanVar(value=True)
    delay = tk.IntVar(value=DEFAULT_DELAY_MS)
    tk.Checkbutton(pace, text="Авто", variable=auto).grid(row=0, column=0)
    tk.Label(pace, text="Задержка, мс:").grid(row=0, column=1)
    tk.Scale(pace, from_=50, to=1500, orient="horizontal", variable=delay,
             length=220).grid(row=0, column=2)

    def finished() -> bool:
        return runtime.snapshot(sample.controller).state is Controller.finish

    def do_start() -> None:
        try:
            request = window.read_start_input()
        except ValueError as exc:
            window.show_error(type("E", (), {"title": "Ввод", "message": str(exc)})())
            return
        if finished():
            runtime.send(sample.controller, Controller.reset)
            runtime.run()
        window.set_graph(request.p, request.edges)
        runtime.send(sample.controller, Controller.start, request)
        runtime.run()

    def step() -> None:
        if finished():
            return
        if runtime.snapshot(sample.view).state is not View.wait:
            runtime.send(sample.view, View.frame_presented)
            runtime.run()
        if finished():
            window.render_controls(DONE_CONTROLS)

    def tick_frame() -> None:
        if not auto.get() or finished():
            return
        step()
        root.after(delay.get(), tick_frame)

    def on_auto_toggle(*_):
        if auto.get():
            root.after(delay.get(), tick_frame)

    window.start_button.configure(command=do_start)
    window.next_button.configure(command=step)
    auto.trace_add("write", on_auto_toggle)
    root.after(DEFAULT_DELAY_MS, tick_frame)

    root.mainloop()


if __name__ == "__main__":
    main()