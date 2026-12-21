"""Запуск Tkinter-демо построения двоичного кода."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection

from labs.greshnyaev.binary_code import Sample, StartInput, build_sample
from labs.greshnyaev.binary_code.automatos import BinaryCodeView
from labs.greshnyaev.binary_code.ui import BinaryCodeWindow


def bind_window(
    root: tk.Misc,
    runtime: Runtime,
    sample: Sample,
    window: BinaryCodeWindow,
) -> TkConnection:
    """Соединяет кнопки окна с View, не давая Window доступ к Runtime."""

    connection = TkConnection(root, runtime, window)
    connection.bind_event(
        window.start_button,
        (sample.view, BinaryCodeView.start_clicked),
        payload_source=FactoryPayloadSource(StartInput, window.read_start_input),
    )
    connection.bind_event(window.next_button, (sample.view, BinaryCodeView.next_clicked))
    connection.bind_event(window.reset_button, (sample.view, BinaryCodeView.reset_clicked))
    connection.bind_event(window.finish_button, (sample.view, BinaryCodeView.finish_clicked))
    connection.bind_command((sample.view, BinaryCodeView.render_data), window.render_data)
    connection.bind_command(
        (sample.view, BinaryCodeView.render_controls),
        window.render_controls,
    )
    connection.bind_command(
        (sample.view, BinaryCodeView.render_status),
        window.render_status,
    )
    return connection


def main() -> None:
    sample = build_sample()
    runtime = Runtime(sample.program)

    root = tk.Tk()
    root.title("CIAO · Двоичный код числа")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = BinaryCodeWindow(root)
    window.grid(row=0, column=0, sticky="nsew")
    root.minsize(780, 650)
    root.update_idletasks()
    width = min(960, max(820, root.winfo_reqwidth()))
    height = min(780, max(680, root.winfo_reqheight()))
    root.geometry(f"{width}x{height}+80+60")

    # Ссылка нужна, чтобы TkConnection пережил возврат из bind_window.
    root._ciao_connection = bind_window(root, runtime, sample, window)  # type: ignore[attr-defined]
    root.mainloop()


if __name__ == "__main__":
    main()


__all__ = ["bind_window", "main"]

