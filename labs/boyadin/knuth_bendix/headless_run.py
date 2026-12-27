from ciao import Runtime

from .automatos.controller import parse_input
from .automatos.view import KnuthBendixView
from .program import build_program


def run_headless(s1: str, s2: str, rules_str: str) -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    request = parse_input(s1, s2, rules_str)
    runtime.send(sample.view, KnuthBendixView.init_clicked, request)
    while True:
        controller = runtime.snapshot(sample.controller)
        if controller.context.phase == 'completed':
            break
        runtime.send(sample.view, KnuthBendixView.next_clicked)
        for _ in range(3):
            runtime.run()
    print('trace:')
    for event in runtime.trace:
        print(f'  {event.object_name}:{event.operation}')
    controller = runtime.snapshot(sample.controller)
    print(f'result: s1={controller.context.s1!r} vs s2={controller.context.s2!r} '
          f'({controller.context.tick_count} ticks, result={controller.context.result!r})')


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 4:
        run_headless(sys.argv[1], sys.argv[2], sys.argv[3])
    else:
        print('usage: python -m labs.boyadin.knuth_bendix.headless_run cba abc ab->ba')
