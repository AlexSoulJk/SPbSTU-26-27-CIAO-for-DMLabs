from ciao import Runtime

from .automatos.controller import parse_input, EuclidController
from .automatos.view import EuclidView
from .program import build_program


def run_calculation(a: int, b: int) -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    request = parse_input(str(a), str(b))
    runtime.send(sample.view, EuclidView.init_clicked, request)
    while True:
        controller = runtime.snapshot(sample.controller)
        if controller.context.phase == 'completed':
            break
        runtime.send(sample.view, EuclidView.next_clicked)
        for _ in range(3):
            runtime.run()
    print('trace:')
    for event in runtime.trace:
        print(f'  {event.object_name}:{event.operation}')
    controller = runtime.snapshot(sample.controller)
    print(f'result: a={controller.context.a} b={controller.context.b}, '
          f'ticks={controller.context.tick_count}')


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 3:
        run_calculation(int(sys.argv[1]), int(sys.argv[2]))
    else:
        print('usage: python -m labs.boyadin.euclidean.headless_run 252 105')
