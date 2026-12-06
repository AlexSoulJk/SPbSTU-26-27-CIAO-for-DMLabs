"""Tkinter-запуск визуализатора алгоритма «Решето Эратосфена»."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.smirnova.eratosthenes import (
    EratosthenesProgram,
    EratosthenesView,
    StartInput,
    build_program,
)
from labs.smirnova.eratosthenes.ui import EratosthenesWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    app: EratosthenesProgram,
    window: EratosthenesWindow,
) -> TkConnection:
    """Привязывает события кнопок и команды отрисовки к TkConnection."""

    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.init_button,
        (app.view, EratosthenesView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(
        window.next_button,
        (app.view, EratosthenesView.next_clicked),
    )
    connection.bind_event(
        window.reset_button,
        (app.view, EratosthenesView.reset_clicked),
    )
    connection.bind_event(
        window.finish_button,
        (app.view, EratosthenesView.finish_clicked),
    )
    connection.bind_command(
        (app.view, EratosthenesView.render_data),
        window.render_data,
    )
    connection.bind_command(
        (app.view, EratosthenesView.render_controls),
        window.render_controls,
    )
    connection.bind_command(
        (app.view, EratosthenesView.render_status),
        window.render_status,
    )
    return connection


def main() -> None:
    app = build_program()
    runtime = Runtime(app.program)

    root = tk.Tk()
    root.title("CIAO — Решето Эратосфена")
    root.geometry("780x580")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    window = EratosthenesWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, app, window)
    root.mainloop()


if __name__ == "__main__":
    main()