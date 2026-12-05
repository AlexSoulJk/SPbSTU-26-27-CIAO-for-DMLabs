import argparse
from . import parsing as model
from ciao import Runtime
from .automatos.view import Display
from .contracts import Input
from .program import build_program


class Session:
    def __init__(self):
        program, self.view = build_program()
        self.runtime = Runtime(program)

    def dispatch(self, command, *args):
        self.runtime.send(self.view, command, *args)
        self.runtime.run(max_steps=None)
        return self.runtime.snapshot(self.view).context.latest

    def start(self, task):
        return self.dispatch(Display.start, Input(task))

    def step(self):
        return self.dispatch(Display.step)


def frames(task):
    session = Session()
    frame = session.start(task)
    yield frame
    while not frame.done:
        frame = session.step()
        yield frame

def main():
    parser = argparse.ArgumentParser(description=model.title)
    parser.add_argument('--input', nargs='+', metavar='ПОЛЕ', help='исходные данные')
    values = parser.parse_args().input or model.example
    if len(values) != len(model.fields):
        parser.error('Ожидаются поля: ' + ', '.join(model.fields))
    try:
        task = model.prepare(*values)
    except ValueError as exc:
        parser.error(str(exc))
    for index, frame in enumerate(frames(task), 1):
        print(f'{index}. {frame.note}')
    print(f"A ⊆ B: {int(frame.result)}")


if __name__ == '__main__':
    main()
