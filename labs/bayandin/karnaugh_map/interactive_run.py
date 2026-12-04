from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.bayandin.karnaugh_map import KMapApp, KMapInput, KMapView, build_program
from labs.bayandin.karnaugh_map.ui import KMapWindow

"""Связывает события виджетов Tkinter с командами View-автомата через TkConnection."""
def bind_ui(root: tk.Misc, rt: Runtime, app: KMapApp, win: KMapWindow) -> TkConnection:
    conn = TkConnection(root, rt, win)
    conn.bind_event(
        win.btn_start,
        (app.view, KMapView.on_start_btn),
        payload_source=FactoryPayloadSource(KMapInput, win.read_input),
    )
    conn.bind_event(win.btn_next, (app.view, KMapView.on_next_btn))
    conn.bind_event(win.btn_reset, (app.view, KMapView.on_reset_btn))
    conn.bind_event(win.btn_finish, (app.view, KMapView.on_finish_btn))
    conn.bind_command((app.view, KMapView.show_data), win.show_data)
    conn.bind_command((app.view, KMapView.show_btns), win.show_btns)
    conn.bind_command((app.view, KMapView.show_status), win.show_status)
    return conn


def main() -> None:
    app = build_program()
    rt = Runtime(app.program)

    root = tk.Tk()
    root.title("CIAO — Заполнение карты Карно")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    win = KMapWindow(root)
    win.grid(row=0, column=0, sticky="nsew")

    bind_ui(root, rt, app, win)
    root.mainloop()


if __name__ == "__main__":
    main()