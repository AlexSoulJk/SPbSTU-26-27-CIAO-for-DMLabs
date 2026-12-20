"""Tkinter-запуск CIAO-визуализатора вычитания."""

from __future__ import annotations

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .automatos import DifferenceView
from .contracts import StartInput
from .program import build_sample
from .ui import Window


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO — вычитание множеств")
    root.columnconfigure(0, weight=1)

    window = Window(root)
    window.grid(row=0, column=0, sticky="nsew")
    connection = TkConnection(root, runtime, window)

    connection.bind_event(
        window.init_button,
        (sample.view, DifferenceView.init_clicked),
        payload_source=FactoryPayloadSource(
            StartInput,
            window.read_start_input,
        ),
    )
    connection.bind_event(
        window.next_button,
        (sample.view, DifferenceView.next_clicked),
    )
    connection.bind_event(
        window.reset_button,
        (sample.view, DifferenceView.reset_clicked),
    )
    connection.bind_event(
        window.finish_button,
        (sample.view, DifferenceView.finish_clicked),
    )
    connection.bind_command(
        (sample.view, DifferenceView.render_data),
        window.render_data,
    )
    connection.bind_command(
        (sample.view, DifferenceView.render_controls),
        window.render_controls,
    )
    connection.bind_command(
        (sample.view, DifferenceView.render_status),
        window.render_status,
    )

    root.mainloop()


if __name__ == "__main__":
    main()
