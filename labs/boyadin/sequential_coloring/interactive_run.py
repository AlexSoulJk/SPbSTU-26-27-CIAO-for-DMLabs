import os
import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from ciao.visualization.ui import BaseWindow

from .automatos.view import SequentialColoringView
from .contracts import StartInput
from .program import build_program
from .ui.window import SequentialColoringWindow


class DesktopWindow(SequentialColoringWindow, BaseWindow):
    pass


def _run_demo(window, root):
    from labs.boyadin.sequential_coloring.demo_driver import run_demo
    run_demo(window, root)


def main() -> None:
    lab = build_program()
    runtime = Runtime(lab.program)
    root = tk.Tk()
    root.title('CIAO — последовательное раскрашивание')
    root.geometry('620x560')
    root.minsize(520, 460)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = DesktopWindow(root)
    window.grid(row=0, column=0, sticky='nsew')
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.start_button, (lab.view, SequentialColoringView.init_clicked),
                          payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.next_button, (lab.view, SequentialColoringView.next_clicked))
    connection.bind_event(window.reset_button, (lab.view, SequentialColoringView.reset_clicked))
    connection.bind_command((lab.view, SequentialColoringView.render), window.render)
    window.on_auto_step = lambda: runtime.send(lab.view, SequentialColoringView.next_clicked)

    def close() -> None:
        window.stop_auto()
        connection.dispose()
        root.destroy()

    root.protocol('WM_DELETE_WINDOW', close)
    _run_demo(window, root)
    root.mainloop()


if __name__ == '__main__':
    main()