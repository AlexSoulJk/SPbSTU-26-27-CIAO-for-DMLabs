
"""Tkinter-запуск TreeDelete через CIAO bindings."""

from __future__ import annotations

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .automatos.view import TreeDeleteView
from .contracts import CalculationMode, StartInput
from .program import build_sample
from .ui.window import TreeDeleteWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample,
    window: TreeDeleteWindow,
) -> TkConnection:
    connection = TkConnection(root, runtime, window)
    view = sample.view

    connection.bind_event(
        window.start_button,
        (view, TreeDeleteView.init_clicked),
        payload_source=FactoryPayloadSource(
            StartInput,
            lambda: window.read_start_input(CalculationMode.STEP_BY_STEP),
        ),
    )

    connection.bind_event(
        window.run_button,
        (view, TreeDeleteView.init_clicked),
        payload_source=FactoryPayloadSource(
            StartInput,
            lambda: window.read_start_input(CalculationMode.RUN_TO_COMPLETION),
        ),
    )

    connection.bind_event(
        window.next_button,
        (view, TreeDeleteView.next_clicked),
    )

    connection.bind_command(
        (view, TreeDeleteView.render_data),
        window.render_data,
    )
    connection.bind_command(
        (view, TreeDeleteView.render_controls),
        window.render_controls,
    )
    connection.bind_command(
        (view, TreeDeleteView.render_status),
        window.render_status,
    )

    return connection


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("Удаление узла из бинарного дерева поиска")
    root.geometry("1100x750")
    root.minsize(750, 550)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    window = TreeDeleteWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, sample, window)

    root.mainloop()


if __name__ == "__main__":
    main()
