# -*- coding: cp1251 -*-

from __future__ import annotations

import tkinter as tk

from ciao import (
    FactoryPayloadSource,
    Runtime,
)

from ciao.visualization.tkinter_connection import (
    TkConnection,
)

from .contracts import StartInput
from .automatos.view import View
from .program import build_sample
from .ui.window import IndependentSetWindow


def bind_window(
    root,
    runtime,
    sample,
    window,
):

    connection = TkConnection(
        root,
        runtime,
        window,
    )

    # Input commands

    connection.bind_event(
        window.init_button,
        (sample.view, View.init_clicked),
        payload_source=FactoryPayloadSource(
            StartInput,
            window.read_start_input,
        ),
    )

    connection.bind_event(
        window.next_button,
        (sample.view, View.next_clicked),
    )

    connection.bind_event(
        window.reset_button,
        (sample.view, View.reset_clicked),
    )

    # Output commands

    connection.bind_command(
        (sample.view, View.render_graph),
        window.render_graph,
    )

    connection.bind_command(
        (sample.view, View.render_degrees),
        window.render_degrees,
    )

    connection.bind_command(
        (sample.view, View.render_status),
        window.render_status,
    )

    connection.bind_command(
        (sample.view, View.render_controls),
        window.render_controls,
    )

    return connection


def main():

    sample = build_sample()

    runtime = Runtime(
        sample.program
    )

    root = tk.Tk()

    root.title(
        "CIAO - Независимое множество вершин"
    )

    root.geometry("1000x700")
    root.minsize(850, 600)

    window = IndependentSetWindow(root)

    window.pack(
        fill="both",
        expand=True,
    )

    connection = bind_window(
        root,
        runtime,
        sample,
        window,
    )

    root.mainloop()


if __name__ == "__main__":
    main()
