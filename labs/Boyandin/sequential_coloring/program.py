import sys
from dataclasses import dataclass
from ciao import FactoryPayloadSource, AutomatonObject, Connection, Program, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from controller import SequentialColoringController, Context, StartInput
from view import SequentialColoringView, ViewContext, SequentialColoringWindow

@dataclass(frozen=True)
class Lab:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject

def build_program() -> Lab:
    controller = AutomatonObject('controller', SequentialColoringController, Context())
    view = AutomatonObject('view', SequentialColoringView, ViewContext())
    program = Program(objects=(controller, view), connections=(Connection((view, SequentialColoringView.start), (controller, SequentialColoringController.start)), Connection((view, SequentialColoringView.request_step), (controller, SequentialColoringController.request_step)), Connection((controller, SequentialColoringController.continue_run), (controller, SequentialColoringController.tick)), Connection((view, SequentialColoringView.reset), (controller, SequentialColoringController.reset)), Connection((controller, SequentialColoringController.draw), (view, SequentialColoringView.draw)), Connection((view, SequentialColoringView.draw_completed), (controller, SequentialColoringController.draw_completed))))
    return Lab(program, controller, view)

def headless_run(graph: str, max_colors: int) -> None:
    from controller import Phase
    lab = build_program()
    runtime = Runtime(lab.program)
    runtime.send(lab.view, SequentialColoringView.init_clicked, StartInput(graph, max_colors))
    for _ in range(3):
        runtime.run()
    for _ in range(50):
        snapshot = runtime.snapshot(lab.view)
        if snapshot.context.phase == Phase.COMPLETED:
            break
        runtime.send(lab.view, SequentialColoringView.next_clicked)
        for _ in range(5):
            runtime.run()
        snapshot = runtime.snapshot(lab.view)
    print(f"result: colors={max((c for c in snapshot.context.colors if c is not None), default=0)}, graph={snapshot.context.edges!r} (phase={snapshot.context.phase})")

def main() -> None:
    import tkinter as tk
    lab = build_program()
    runtime = Runtime(lab.program)
    root = tk.Tk()
    root.title('CIAO — последовательное раскрашивание')
    root.geometry('600x520')
    root.minsize(500, 400)
    window = SequentialColoringWindow(root)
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
    root.mainloop()
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--headless':
        headless_run(sys.argv[2], int(sys.argv[3]))
    else:
        main()