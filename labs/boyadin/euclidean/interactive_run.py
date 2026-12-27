import os
import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from ciao.visualization.ui import BaseWindow

from .automatos.view import EuclidView
from .contracts import StartInput
from .program import build_program
from .ui.window import EuclidWindow


class DesktopWindow(EuclidWindow, BaseWindow):
    pass


def _run_demo(window, root):
    from labs.boyadin.euclidean.demo_driver import run_demo
    run_demo(window, root)


def main() -> None:
    lab = build_program()
    runtime = Runtime(lab.program)
    root = tk.Tk()
    root.title('CIAO — алгоритм Евклида')
    root.geometry('720x640')
    root.minsize(620, 520)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = DesktopWindow(root)
    window.grid(row=0, column=0, sticky='nsew')
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.init_button, (lab.view, EuclidView.init_clicked),
                          payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.next_button, (lab.view, EuclidView.next_clicked))
    connection.bind_event(window.reset_button, (lab.view, EuclidView.reset_clicked))
    connection.bind_command((lab.view, EuclidView.render), window.render)
    window.on_auto_step = lambda: runtime.send(lab.view, EuclidView.next_clicked)

    def close() -> None:
        window.stop_auto()
        connection.dispose()
        root.destroy()

    root.protocol('WM_DELETE_WINDOW', close)
    _run_demo(window, root)
    root.mainloop()


if __name__ == '__main__':
    main()