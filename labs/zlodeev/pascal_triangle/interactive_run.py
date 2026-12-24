from __future__ import annotations
import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from labs.zlodeev.pascal_triangle import Bounds, Rows, View, StartInput, build_sample
from labs.zlodeev.pascal_triangle.contracts import DONE_CONTROLS, INITIAL_CONTROLS
from labs.zlodeev.pascal_triangle.ui import Window

DEFAULT_DELAY_MS = 200
CTRL_NAMES = ("b", "rows")


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)
    root = tk.Tk()
    root.title("CIAO — Треугольник Паскаля")
    root.columnconfigure(0, weight=1)
    window = Window(root)
    window.grid(row=0, column=0, sticky="nsew")

    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.start_button,
        (sample.bounds, Bounds.start),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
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

    baseline = [0]

    timer = [None]

    def schedule() -> None:
        if timer[0] is not None:
            root.after_cancel(timer[0])
        timer[0] = root.after(delay.get(), tick_frame)

    def refresh_ticks() -> None:
        n = sum(1 for e in runtime.trace[baseline[0]:]
                if e.operation == "tick" and e.object_name in CTRL_NAMES)
        window.render_ticks(n)

    def finished() -> bool:
        return runtime.snapshot(sample.bounds).state is Bounds.finish

    def reset_automata() -> None:
        if runtime.snapshot(sample.bounds).state is not Bounds.start_state:
            runtime.send(sample.bounds, Bounds.reset)
        if runtime.snapshot(sample.rows).state is not Rows.idle:
            runtime.send(sample.rows, Rows.reset)
        if runtime.snapshot(sample.view).state is not View.ready:
            runtime.send(sample.view, View.reset)
        runtime.run()

    def do_start() -> None:
        try:
            request = window.read_start_input()
        except ValueError as exc:
            window.show_error(type("E", (), {"title": "Ввод", "message": str(exc)})())
            return
        if finished():
            reset_automata()
        baseline[0] = len(runtime.trace)
        runtime.send(sample.bounds, Bounds.start, request)
        runtime.run()
        refresh_ticks()
        if auto.get():
            schedule()

    def step() -> None:
        if finished():
            return
        if runtime.snapshot(sample.view).state is not View.ready:
            runtime.send(sample.view, View.frame_presented)
            runtime.run()
        refresh_ticks()
        if finished():
            window.render_controls(DONE_CONTROLS)

    def fast_forward() -> None:
        while not finished():
            if runtime.snapshot(sample.view).state is View.ready:
                break
            runtime.send(sample.view, View.frame_presented)
            runtime.run()
        refresh_ticks()
        if finished():
            window.render_controls(DONE_CONTROLS)

    def do_reset() -> None:
        reset_automata()
        baseline[0] = len(runtime.trace)
        window.reset_view()
        window.render_ticks(0)
        window.render_controls(INITIAL_CONTROLS)

    def tick_frame() -> None:
        if not auto.get() or finished():
            return
        step()
        schedule()

    def on_auto_toggle(*_):
        if auto.get():
            schedule()

    window.next_button.configure(command=step)
    window.reset_button.configure(command=do_reset)
    window.finish_button.configure(command=fast_forward)
    auto.trace_add("write", on_auto_toggle)
    schedule()

    root.mainloop()


if __name__ == "__main__":
    main()