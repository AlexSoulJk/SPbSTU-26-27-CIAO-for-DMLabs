
"""Графический запуск Фано через TkConnection."""

import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from .automatos.view import FanoView
from .contracts import CalculationMode, StartInput
from .program import build_sample
from .ui.window import FanoWindow


def main():
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("Лабораторная работа — алгоритм Фано")
    root.geometry("1000x750")
    root.minsize(800, 600)

    window = FanoWindow(root)
    window.pack(fill=tk.BOTH, expand=True)

    connection = TkConnection(root, runtime, window)

    connection.bind_event(
        window.start_button,
        (sample.view, FanoView.init_clicked),
        payload_source=FactoryPayloadSource(
            StartInput,
            lambda: window.read_start_input(
                CalculationMode.STEP_BY_STEP
            ),
        ),
    )

    connection.bind_event(
        window.run_button,
        (sample.view, FanoView.init_clicked),
        payload_source=FactoryPayloadSource(
            StartInput,
            lambda: window.read_start_input(
                CalculationMode.RUN_TO_COMPLETION
            ),
        ),
    )

    connection.bind_event(
        window.next_button,
        (sample.view, FanoView.next_clicked),
    )

    connection.bind_command(
        (sample.view, FanoView.render_data),
        window.render_data,
    )

    connection.bind_command(
        (sample.view, FanoView.render_status),
        window.render_status,
    )

    connection.bind_command(
        (sample.view, FanoView.render_controls),
        window.render_controls,
    )

    root.mainloop()


if __name__ == "__main__":
    main()
