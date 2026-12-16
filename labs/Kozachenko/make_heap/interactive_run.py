"""Tkinter-запуск визуализатора Окучивания."""
from __future__ import annotations
import tkinter as tk
from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from .program import build_sample
from .ui.heap_window import HeapWindow
from .automatos import HeapView
from .contracts import StartInput


def main():
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO — Окучивание (MakeHeap)")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = HeapWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.buttons["init"],
        (sample.view, HeapView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.buttons["next"], (sample.view, HeapView.next_clicked))
    connection.bind_event(window.buttons["reset"], (sample.view, HeapView.reset_clicked))
    connection.bind_event(window.buttons["finish"], (sample.view, HeapView.finish_clicked))
    connection.bind_command((sample.view, HeapView.render_data), window.render_data)
    connection.bind_command((sample.view, HeapView.render_controls), window.render_controls)
    connection.bind_command((sample.view, HeapView.render_status), window.render_status)

    root.mainloop()


if __name__ == "__main__":
    main()