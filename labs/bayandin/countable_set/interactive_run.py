"""Tkinter-запуск визуализатора конечных подмножеств N."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.bayandin.countable_set import SubsetsProgram, SubsetsView, build_program
from labs.bayandin.countable_set.ui import SubsetsWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    app: SubsetsProgram,
    window: SubsetsWindow,
) -> TkConnection:
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.start_button, (app.view, SubsetsView.start_clicked))
    connection.bind_event(window.next_button, (app.view, SubsetsView.next_clicked))
    connection.bind_event(window.reset_button, (app.view, SubsetsView.reset_clicked))
    connection.bind_event(window.finish_button, (app.view, SubsetsView.finish_clicked))
    connection.bind_command((app.view, SubsetsView.render_data), window.render_data)
    connection.bind_command((app.view, SubsetsView.render_controls), window.render_controls)
    connection.bind_command((app.view, SubsetsView.render_status), window.render_status)
    return connection


def main() -> None:
    app = build_program()
    runtime = Runtime(app.program)

    root = tk.Tk()
    root.title("CIAO — Перечисление конечных подмножеств N")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    window = SubsetsWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, app, window)
    root.mainloop()


if __name__ == "__main__":
    main()