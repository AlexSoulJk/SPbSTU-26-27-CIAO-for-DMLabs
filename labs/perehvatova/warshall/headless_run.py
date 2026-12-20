from ciao import Runtime
from .automatos.view import View
from .program import build_program
from .contracts import StartInput, Frame


def run(request: StartInput) -> Frame:
    demo = build_program()
    runtime = Runtime(demo.program)
    runtime.send(demo.view, View.start_clicked, request)
    runtime.run()
    while True:
        frame = runtime.snapshot(demo.view).context.frame
        if frame is None:
            raise RuntimeError("View не получил снимок")
        if frame.finished:
            return frame
        runtime.send(demo.view, View.next_clicked)
        runtime.run()
