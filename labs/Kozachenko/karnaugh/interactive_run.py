"""Tkinter-запуск визуализатора Карты Карно."""
from __future__ import annotations
import tkinter as tk
from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from .program import build_program
from .automatos import KarnaughView
from .ui.karnaugh_window import KarnaughWindow
from .contracts import KarnaughInput


def main():
    app = build_program()
    rt = Runtime(app.program)

    root = tk.Tk()
    root.title("CIAO — Заполнение карты Карно (код Грея)")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    win = KarnaughWindow(root)
    win.grid(row=0, column=0, sticky="nsew")

    conn = TkConnection(root, rt, win)
    conn.bind_event(
        win.btn_start,
        (app.view, KarnaughView.on_start_btn),
        payload_source=FactoryPayloadSource(KarnaughInput, win.read_input),
    )
    conn.bind_event(win.btn_next, (app.view, KarnaughView.on_next_btn))
    conn.bind_event(win.btn_reset, (app.view, KarnaughView.on_reset_btn))
    conn.bind_event(win.btn_finish, (app.view, KarnaughView.on_finish_btn))
    conn.bind_command((app.view, KarnaughView.show_data), win.show_data)
    conn.bind_command((app.view, KarnaughView.show_btns), win.show_btns)
    conn.bind_command((app.view, KarnaughView.show_status), win.show_status)
    conn.bind_command((app.view, KarnaughView.close_window), win.close_window)

    root.mainloop()


if __name__ == "__main__":
    main()