import tkinter as tk
from ciao import FactoryPayloadSource, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from .contracts import StartInput
from .automatos.view import View
from .program import build_program
from .ui.window import Window


def main() -> None:
    demo = build_program()
    root = tk.Tk()
    root.title("Алгоритм Квайна: минимизация ДНФ")
    root.geometry("920x720")
    root.minsize(760, 580)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = Window(root)
    window.grid(sticky="nsew")
    runtime = Runtime(demo.program)
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.start_button, (demo.view, View.start_clicked),
                          payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.next_button, (demo.view, View.next_clicked))
    connection.bind_command((demo.view, View.render), window.render)
    connection.bind_command((demo.view, View.busy), window.busy)
    root.mainloop()


if __name__ == "__main__":
    main()
