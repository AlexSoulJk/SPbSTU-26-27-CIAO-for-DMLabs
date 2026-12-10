"""Настройка TkConnection и запуск окна (в том числе из Visual Studio)."""
import sys
import tkinter as tk
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from ciao.visualization.ui import BaseWindow
from labs.machnev.euclidean_algorithm.automatos.view import EuclidView
from labs.machnev.euclidean_algorithm.contracts import StartInput
from labs.machnev.euclidean_algorithm.program import build_program
from labs.machnev.euclidean_algorithm.ui.window import EuclidWindow


class DesktopWindow(EuclidWindow, BaseWindow):
    """Окно удовлетворяет контракту CIAO BaseWindow."""


def main() -> None:
    lab = build_program()
    runtime = Runtime(lab.program)
    root = tk.Tk()
    root.title("CIAO — алгоритм Евклида")
    root.geometry("870x680")
    root.minsize(760, 600)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = DesktopWindow(root)
    window.grid(row=0, column=0, sticky="nsew")
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.init_button, (lab.view, EuclidView.init_clicked),
                          payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.next_button, (lab.view, EuclidView.next_clicked))
    connection.bind_event(window.reset_button, (lab.view, EuclidView.reset_clicked))
    connection.bind_command((lab.view, EuclidView.render), window.render)
    # Таймер посылает то же provided-событие, которое посылает ручная кнопка.
    # TkConnection подхватит сообщение своим FIFO watcher.
    window.on_auto_step = lambda: runtime.send(lab.view, EuclidView.next_clicked)

    def close() -> None:
        window.stop_auto()
        connection.dispose()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()


if __name__ == "__main__":
    main()
