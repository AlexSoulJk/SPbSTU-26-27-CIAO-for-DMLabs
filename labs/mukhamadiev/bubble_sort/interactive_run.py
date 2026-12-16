"""Запуск графического визуализатора Bubble Sort через TkConnection."""

from __future__ import annotations
import tkinter as tk
from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from .automatos import BubbleView
from .contracts import StartRequest
from .program import build_program
from .ui import BubbleSortWindow


def main() -> None:
    sample = build_program()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("Bubble Sort - пошаговый симулятор")
    root.minsize(820, 560)

    window = BubbleSortWindow(root)
    window.pack(fill="both", expand=True)

    connection = TkConnection(root, runtime, window)

    connection.bind_event(
        window.start_button,
        (sample.view, BubbleView.start_clicked),
        payload_source=FactoryPayloadSource(StartRequest, window.read_start_input),
    )
    connection.bind_event(window.next_button, (sample.view, BubbleView.next_clicked))
    connection.bind_event(window.reset_button, (sample.view, BubbleView.reset_clicked))

    connection.bind_command((sample.view, BubbleView.render_board), window.render_board)
    connection.bind_command(
        (sample.view, BubbleView.render_controls), window.render_controls
    )
    connection.bind_command((sample.view, BubbleView.render_status), window.render_status)

    def close_window() -> None:
        connection.dispose()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close_window)
    root.mainloop()


if __name__ == "__main__":
    main()
