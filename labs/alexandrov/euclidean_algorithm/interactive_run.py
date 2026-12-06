
"""Tkinter-запуск алгоритма Евклида через CIAO bindings."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.alexandrov.euclidean_algorithm import (
    Sample,
    StartInput,
    build_sample,
)
from labs.alexandrov.euclidean_algorithm.automatos import EuclideanView
from labs.alexandrov.euclidean_algorithm.ui import EuclideanWindow


def _bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: Sample,
    window: EuclideanWindow,
) -> TkConnection:
    """Связывает элементы интерфейса с командами View."""

    connection = TkConnection(root, runtime, window)

    connection.bind_event(
        window.init_button,
        (sample.view, EuclideanView.init_clicked),
        payload_source=FactoryPayloadSource(
            StartInput,
            window.read_start_input,
        ),
    )

    connection.bind_event(
        window.next_button,
        (sample.view, EuclideanView.next_clicked),
    )

    connection.bind_event(
        window.reset_button,
        (sample.view, EuclideanView.reset_clicked),
    )

    connection.bind_event(
        window.finish_button,
        (sample.view, EuclideanView.finish_clicked),
    )

    connection.bind_command(
        (sample.view, EuclideanView.render_data),
        window.render_data,
    )

    connection.bind_command(
        (sample.view, EuclideanView.render_controls),
        window.render_controls,
    )

    connection.bind_command(
        (sample.view, EuclideanView.render_status),
        window.render_status,
    )

    return connection


def main() -> None:
    """Создаёт и запускает приложение."""

    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO — Algorithm of Euclid")
    root.geometry("680x390")
    root.minsize(600, 350)

    root.columnconfigure(0, weight=1)

    window = EuclideanWindow(root)
    window.grid(row=0, column=0, sticky="nsew")

    _bind_window(root, runtime, sample, window)

    root.mainloop()


if __name__ == "__main__":
    main()
