import sys
from dataclasses import dataclass
from ciao import FactoryPayloadSource, AutomatonObject, Connection, Program, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from ciao.visualization.ui import BaseWindow
from controller import EuclidController, EuclidContext, Phase, Snapshot, parse_input, StartInput
from view import EuclidView, ViewContext, EuclidWindow

@dataclass(frozen=True)
class Lab:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject

def build_program() -> Lab:
    controller = AutomatonObject('controller', EuclidController, EuclidContext())
    view = AutomatonObject('view', EuclidView, ViewContext())
    program = Program(objects=(controller, view), connections=(Connection((view, EuclidView.start), (controller, EuclidController.start)), Connection((view, EuclidView.request_step), (controller, EuclidController.request_step)), Connection((controller, EuclidController.continue_run), (controller, EuclidController.tick)), Connection((view, EuclidView.reset), (controller, EuclidController.reset)), Connection((controller, EuclidController.draw), (view, EuclidView.draw)), Connection((view, EuclidView.draw_completed), (controller, EuclidController.draw_completed))))
    return Lab(program, controller, view)

def main() -> None:
    import tkinter as tk
    lab = build_program()
    runtime = Runtime(lab.program)
    root = tk.Tk()
    root.title('CIAO — алгоритм Евклида')
    root.geometry('870x680')
    root.minsize(760, 600)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    window = EuclidWindow(root)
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
    root.mainloop()


def headless_run(a: str, b: str) -> None:
    lab = build_program()
    runtime = Runtime(lab.program)
    request = parse_input(a, b)
    runtime.send(lab.view, EuclidView.init_clicked, request)
    runtime.run()
    while True:
        snapshot = runtime.snapshot(lab.controller)
        if snapshot.context.phase == Phase.COMPLETED:
            break
        runtime.send(lab.view, EuclidView.next_clicked)
        runtime.run()
    view_snapshot = runtime.snapshot(lab.view)
    print(f'НОД({request.a}, {request.b}) = {view_snapshot.context.data.a}')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--headless':
        headless_run(sys.argv[2], sys.argv[3])
    else:
        main()