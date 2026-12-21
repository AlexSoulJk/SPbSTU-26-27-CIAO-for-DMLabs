"""Tkinter-запуск визуализатора Окучивания."""
from __future__ import annotations
import tkinter as tk
from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from .program import build_program
from .automatos import HeapView
from .ui.heap_window import HeapWindow
from .contracts import HeapInput


def main():
    app = build_program()
    rt = Runtime(app.program)

    root = tk.Tk()
    root.title("CIAO — Окучивание (MakeHeap)")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    win = HeapWindow(root)
    win.grid(row=0, column=0, sticky="nsew")

    conn = TkConnection(root, rt, win)
    conn.bind_event(
        win.btn_start,
        (app.view, HeapView.on_start_btn),
        payload_source=FactoryPayloadSource(HeapInput, win.read_input),
    )
    conn.bind_event(win.btn_next, (app.view, HeapView.on_next_btn))
    conn.bind_event(win.btn_reset, (app.view, HeapView.on_reset_btn))
    conn.bind_event(win.btn_finish, (app.view, HeapView.on_finish_btn))
    conn.bind_command((app.view, HeapView.show_data), win.show_data)
    conn.bind_command((app.view, HeapView.show_btns), win.show_btns)
    conn.bind_command((app.view, HeapView.show_status), win.show_status)
    conn.bind_command((app.view, HeapView.close_window), win.close_window)

    root.mainloop()


if __name__ == "__main__":
    main()