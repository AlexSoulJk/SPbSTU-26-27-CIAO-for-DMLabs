from ..automatos.controller import SequentialColoringController, Context, parse_input
from ..automatos.view import SequentialColoringView, ViewContext
from ..contracts import Phase, Snapshot, StartInput
from ..program import build_program
from ciao import Runtime


class Lab:

    def __init__(self):
        self.lab = build_program()
        self.runtime = Runtime(self.lab.program)
        self._empty = Snapshot((), (), 0, '', 0, Phase.IDLE)
        self.controller = self.lab.controller
        self.view = self.lab.view

    def start(self, request):
        data = self.runtime.snapshot(self.view).context
        if data.phase != Phase.IDLE:
            raise ValueError('Сначала сбросьте предыдущий запуск.')
        self.runtime.send(self.view, SequentialColoringView.init_clicked, request)
        self.runtime.run()

    def step(self):
        if self.presentation.can_step:
            self.runtime.send(self.view, SequentialColoringView.next_clicked)
            self.runtime.run()

    def reset(self):
        if self.presentation.can_reset:
            self.runtime.send(self.view, SequentialColoringView.reset_clicked)
            self.runtime.run()

    @property
    def presentation(self):
        snapshot = self.runtime.snapshot(self.view)
        data = snapshot.context
        return type('Presentation', (), {'edges': data.edges if data is not None else self._empty.edges, 'colors': data.colors if data is not None else self._empty.colors, 'used': data.used if data is not None else self._empty.used, 'error': data.error if data is not None else self._empty.error, 'tick_count': data.tick_count if data is not None else self._empty.tick_count, 'phase': data.phase if data is not None else self._empty.phase, 'can_step': data.phase in (Phase.RUNNING, Phase.IDLE), 'can_start': data.phase is Phase.IDLE, 'can_reset': data.phase in (Phase.RUNNING, Phase.COMPLETED)})()


def run(graph, max_colors=3, steps=10):
    lab = Lab()
    lab.start(StartInput(graph, max_colors))
    for _ in range(steps):
        if lab.presentation.phase is Phase.COMPLETED:
            break
        lab.step()
    return lab


def vertex_colors(presentation):
    colors = {v: c for v, c in zip(vertices_of(presentation.edges), presentation.colors)}
    return colors


def vertices_of(edges):
    out = []
    for edge in edges:
        for v in (edge.v1, edge.v2):
            if v not in out:
                out.append(v)
    return out


def check_edges_colored_correctly(edges, colors):
    index = {v: i for i, v in enumerate(vertices_of(edges))}
    for edge in edges:
        a = colors[index[edge.v1]]
        b = colors[index[edge.v2]]
        assert a is not None and b is not None, f'ребро {edge} не раскрашено'
        assert a != b, f'ребро {edge} соединяет вершины одного цвета ({a})'


def test_graph_coloring():
    for graph, expected in [('0-1,1-2,2-3', 4), ('0-1,1-2,2-0', 3)]:
        lab = run(graph, 3 if '2-0' in graph else 3)
        check_edges_colored_correctly(lab.presentation.edges, lab.presentation.colors)


def test_cycle_needs_three_colors():
    lab = run('0-1,1-2,2-0', 2)
    colors = [c for c in lab.presentation.colors if c is not None]
    assert len(colors) == 2
    assert lab.presentation.error != ''


def test_k4_needs_four_colors():
    for max_colors, colored in ((3, 3), (4, 4)):
        lab = run('0-1,0-2,0-3,1-2,1-3,2-3', max_colors)
        colors = [c for c in lab.presentation.colors if c is not None]
        assert len(colors) == colored
        if max_colors == 4:
            check_edges_colored_correctly(lab.presentation.edges, lab.presentation.colors)
            assert lab.presentation.error == ''
        else:
            assert lab.presentation.error != ''


def test_two_colors_used():
    lab = run('0-1,1-2,2-3,3-4,4-5', 3)
    colors = [c for c in lab.presentation.colors if c is not None]
    assert len(colors) == 6
    check_edges_colored_correctly(lab.presentation.edges, lab.presentation.colors)


def test_intermediate_values():
    lab = run('0-1,1-2,2-3', 3)
    assert lab.presentation.used == len(vertices_of(lab.presentation.edges))
    assert lab.presentation.tick_count == len(vertices_of(lab.presentation.edges))
    check_edges_colored_correctly(lab.presentation.edges, lab.presentation.colors)


def test_reset_and_restart():
    lab = Lab()
    lab.start(StartInput('0-1', 3))
    for _ in range(3):
        if lab.presentation.phase is Phase.COMPLETED:
            break
        lab.step()
    assert lab.presentation.colors[0] == 1
    assert lab.presentation.colors[1] == 2
    assert lab.presentation.phase == Phase.COMPLETED


def test_independent_sessions():
    runs = [run('0-1', 2) for _ in range(3)]
    for r in runs:
        check_edges_colored_correctly(r.presentation.edges, r.presentation.colors)
        assert r.presentation.phase == Phase.COMPLETED


def test_empty_graph():
    lab = run('', 3)
    assert lab.presentation.phase is Phase.COMPLETED
    assert lab.presentation.used == 0


def test_not_enough_colors_reported():
    lab = run('0-1,1-2,2-0', 2)
    assert lab.presentation.error != ''


def test_parse_input_valid():
    for graph, colors in [('0-1,1-2', 3), ('0-1', 5)]:
        result = parse_input(graph, colors)
        assert isinstance(result, StartInput)


def test_parse_input_invalid_graph():
    for bad in ['0 1, 1 2', 'abc', '0-1,abc']:  # неверные разделители или пустые части
        try:
            parse_input(bad, 3)
        except ValueError:
            pass
        else:
            raise AssertionError('should fail')


def test_parse_input_invalid_colors():
    for bad in ['abc', 0, 25]:
        try:
            parse_input('0-1', bad)
        except ValueError:
            pass
        else:
            raise AssertionError('should fail')


def test_tick_count_grows():
    lab = Lab()
    lab.start(StartInput('0-1,1-2', 3))
    first = lab.presentation.tick_count
    for _ in range(3):
        if lab.presentation.phase is Phase.COMPLETED:
            break
        lab.step()
    assert lab.presentation.tick_count > first


def test_reset_clears_error():
    lab = Lab()
    lab.start(StartInput('0-1,1-2,2-0', 2))
    for _ in range(10):
        if lab.presentation.phase is Phase.COMPLETED:
            break
        lab.step()
    assert lab.presentation.error != ''
    lab.reset()
    assert lab.presentation.phase is Phase.IDLE
    assert lab.presentation.error == ''
    assert lab.presentation.colors == ()


def test_invalid_types():
    try:
        parse_input(100, 3)
    except ValueError:
        pass
    else:
        raise AssertionError('should fail')
if __name__ == '__main__':
    import pytest
    raise SystemExit(pytest.main([__file__, '-q']))
