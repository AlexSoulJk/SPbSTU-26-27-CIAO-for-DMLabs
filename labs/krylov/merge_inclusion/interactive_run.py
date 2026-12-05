import tkinter as tk

from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from .automatos.view import Display
from .contracts import Input
from .program import build_program
from .ui.window import Window


def connect(root, window):
    program, view = build_program()
    link = TkConnection(root, Runtime(program), window)
    link.bind_event(window.begin, (view, Display.start),
                    payload_source=FactoryPayloadSource(Input, window.read_input))
    link.bind_event(window.next, (view, Display.step))
    link.bind_command((view, Display.paint), window.show)
    return link


def main():
    root = tk.Tk()
    window = Window(root)
    link = connect(root, window)
    try:
        root.mainloop()
    finally:
        link.dispose()


if __name__ == '__main__':
    main()
