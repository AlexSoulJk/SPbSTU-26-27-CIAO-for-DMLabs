"""Tkinter-запуск визуализатора перечисления подмножеств N."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.smirnova.countable_set import (
    CountableSetProgram,
    CountableSetView,
    StartInput,
    build_program,
)
from labs.smirnova.countable_set.ui import CountableSetWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    app: CountableSetProgram,
    window: CountableSetWindow,
) -> TkConnection:
    """Привязывает события кнопок и команды отрисовки к TkConnection."""

    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.init_button,
        (app.view, CountableSetView.init_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(
        window.next_button,
        (app.view, CountableSetView.next_clicked),
    )
    connection.bind_event(
        window.reset_button,
        (app.view, CountableSetView.reset_clicked),
    )
    connection.bind_event(
        window.finish_button,
        (app.view, CountableSetView.finish_clicked),
    )
    connection.bind_command(
        (app.view, CountableSetView.render_data),
        window.render_data,
    )
    connection.bind_command(
        (app.view, CountableSetView.render_controls),
        window.render_controls,
    )
    connection.bind_command(
        (app.view, CountableSetView.render_status),
        window.render_status,
    )
    return connection


def main() -> None:
    app = build_program()
    runtime = Runtime(app.program)

    root = tk.Tk()
    root.title("CIAO — Перечисление конечных подмножеств N")
    root.geometry("760x500")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    window = CountableSetWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, app, window)
    root.mainloop()


if __name__ == "__main__":
    main()