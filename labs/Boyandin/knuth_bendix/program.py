import sys
from dataclasses import dataclass
from ciao import FactoryPayloadSource, AutomatonObject, Connection, Program, Runtime
from ciao.visualization.tkinter_connection import TkConnection
from controller import KnuthBendixController, Context, StartInput
from view import KnuthBendixView, ViewContext, KnuthBendixWindow

@dataclass(frozen=True)
class Lab:
    program: Program
    controller: AutomatonObject
    view: AutomatonObject

def build_program() -> Lab:
    controller = AutomatonObject('controller', KnuthBendixController, Context())
    view = AutomatonObject('view', KnuthBendixView, ViewContext())
    program = Program(objects=(controller, view), connections=(Connection((view, KnuthBendixView.start), (controller, KnuthBendixController.start)), Connection((view, KnuthBendixView.request_step), (controller, KnuthBendixController.request_step)), Connection((controller, KnuthBendixController.continue_run), (controller, KnuthBendixController.tick)), Connection((view, KnuthBendixView.reset), (controller, KnuthBendixController.reset)), Connection((controller, KnuthBendixController.draw), (view, KnuthBendixView.draw)), Connection((view, KnuthBendixView.draw_completed), (controller, KnuthBendixController.draw_completed))))
    return Lab(program, controller, view)

def headless_run(s1: str, s2: str, rules_str: str) -> None:
    from controller import RewriteRule, Phase
    if not rules_str.strip():
        rules = ()
    else:
        rules = tuple((RewriteRule(lhs.strip(), rhs.strip()) for lhs, rhs in (r.split('->') for r in rules_str.split(','))))
    lab = build_program()
    runtime = Runtime(lab.program)
    runtime.send(lab.view, KnuthBendixView.init_clicked, StartInput(s1, s2, rules))
    for _ in range(3):
        runtime.run()
    for _ in range(50):
        snapshot = runtime.snapshot(lab.view)
        if snapshot.context.phase == Phase.COMPLETED:
            break
        runtime.send(lab.view, KnuthBendixView.next_clicked)
        for _ in range(5):
            runtime.run()
        snapshot = runtime.snapshot(lab.view)
    print(f'result: {snapshot.context.s1!r} vs {snapshot.context.s2!r} ({len(snapshot.context.trace)} steps)')

def main() -> None:
    import tkinter as tk
    lab = build_program()
    runtime = Runtime(lab.program)
    root = tk.Tk()
    root.title('CIAO — алгоритм Кнута-Бендикса')
    root.geometry('600x520')
    root.minsize(500, 400)
    window = KnuthBendixWindow(root)
    window.grid(row=0, column=0, sticky='nsew')
    connection = TkConnection(root, runtime, window)
    connection.bind_event(window.init_button, (lab.view, KnuthBendixView.init_clicked),
                          payload_source=FactoryPayloadSource(StartInput, window.read_start_input))
    connection.bind_event(window.next_button, (lab.view, KnuthBendixView.next_clicked))
    connection.bind_event(window.reset_button, (lab.view, KnuthBendixView.reset_clicked))
    connection.bind_command((lab.view, KnuthBendixView.render), window.render)
    window.on_auto_step = lambda: runtime.send(lab.view, KnuthBendixView.next_clicked)

    def close() -> None:
        window.stop_auto()
        connection.dispose()
        root.destroy()
    root.protocol('WM_DELETE_WINDOW', close)
    root.mainloop()
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--headless':
        headless_run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main()