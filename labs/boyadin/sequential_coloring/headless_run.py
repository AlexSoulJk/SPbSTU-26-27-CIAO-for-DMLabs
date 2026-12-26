from ciao import Runtime

from .automatos.controller import parse_input
from .automatos.view import SequentialColoringView
from .program import build_program


def run_headless(graph: str, max_colors: int) -> None:
    sample = build_program()
    runtime = Runtime(sample.program)
    request = parse_input(graph, max_colors)
    runtime.send(sample.view, SequentialColoringView.init_clicked, request)
    while True:
        snapshot = runtime.snapshot(sample.view)
        if snapshot.context.phase == 'completed':
            break
        runtime.send(sample.view, SequentialColoringView.next_clicked)
        for _ in range(3):
            runtime.run()
    print('trace:')
    for event in runtime.trace:
        print(f'  {event.object_name}:{event.operation}')
    colors = [c for c in snapshot.context.colors if c is not None]
    print(f'result: {snapshot.context.edges!r} ({len(colors)} colored, '
          f'{runtime.snapshot(sample.view).context.tick_count} ticks, error={snapshot.context.error!r})')


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 3:
        run_headless(sys.argv[1], int(sys.argv[2]))
    else:
        print('usage: python -m labs.boyadin.sequential_coloring.headless_run "0-1,1-2,2-3" 3')
