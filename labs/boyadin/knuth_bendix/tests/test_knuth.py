from ..contracts import Phase, Snapshot, StartInput, RewriteRule
from ..automatos.controller import KnuthBendixController, Context, parse_input
from ..automatos.view import KnuthBendixView, ViewContext
from ..program import build_program
from ciao import Runtime


class Lab:

    def __init__(self):
        self.lab = build_program()
        self.runtime = Runtime(self.lab.program)
        self._empty = Snapshot('', '', (), 'in_progress', 0, Phase.IDLE)
        self.controller = self.lab.controller
        self.view = self.lab.view

    def start(self, request):
        data = self.runtime.snapshot(self.view).context
        if data.phase != Phase.IDLE:
            raise ValueError('Сначала сбросьте предыдущий запуск.')
        self.runtime.send(self.view, KnuthBendixView.init_clicked, request)
        self.runtime.run()

    def step(self):
        if self.presentation.can_step:
            self.runtime.send(self.view, KnuthBendixView.next_clicked)
            self.runtime.run()

    def reset(self):
        if self.presentation.can_reset:
            self.runtime.send(self.view, KnuthBendixView.reset_clicked)
            self.runtime.run()

    @property
    def presentation(self):
        snapshot = self.runtime.snapshot(self.view)
        data = snapshot.context
        return type('Presentation', (), {'s1': data.s1 if data is not None else self._empty.s1, 's2': data.s2 if data is not None else self._empty.s2, 'trace': data.trace if data is not None else self._empty.trace, 'result': data.result if data is not None else self._empty.result, 'tick_count': data.tick_count if data is not None else self._empty.tick_count, 'phase': data.phase if data is not None else self._empty.phase, 'can_step': data.phase in (Phase.RUNNING, Phase.IDLE), 'can_start': data.phase is Phase.IDLE, 'can_reset': data.phase in (Phase.RUNNING, Phase.COMPLETED)})()


def run(s1, s2, rules):
    lab = Lab()
    lab.start(StartInput(s1, s2, rules))
    for _ in range(100):
        if lab.presentation.phase is Phase.COMPLETED:
            break
        lab.step()
    return lab


def test_rule_application():
    lab = run('cba', 'abc', (RewriteRule('ab', 'ba'), RewriteRule('bc', 'cb')))
    assert lab.presentation.s1 == 'cba' and lab.presentation.s2 == 'bac'
    assert lab.presentation.trace == ('ab -> ba',)


def test_intermediate_values():
    lab = Lab()
    lab.start(StartInput('cba', 'abc', (RewriteRule('ab', 'ba'),)))
    assert lab.presentation.s1 == 'cba' and lab.presentation.s2 == 'abc'
    lab.step()
    assert lab.presentation.s2 == 'bac'
    assert lab.presentation.trace == ('ab -> ba',)
    assert lab.presentation.tick_count == 1
    assert lab.presentation.result == 'in_progress'


def test_no_applicable_rules_terminates():
    lab = run('cba', 'abc', (RewriteRule('xx', 'yy'),))
    assert lab.presentation.phase is Phase.COMPLETED
    assert lab.presentation.result == 'not_equal'
    assert lab.presentation.trace == ()
    assert lab.presentation.tick_count > 0


def test_identical_strings():
    lab = Lab()
    lab.start(StartInput('abc', 'abc', (RewriteRule('ab', 'ba'),)))
    for _ in range(10):
        if lab.presentation.phase is Phase.COMPLETED:
            break
        lab.step()
    assert lab.presentation.s1 == lab.presentation.s2
    assert lab.presentation.result == 'equal'


def test_reset_and_restart():
    lab = Lab()
    lab.start(StartInput('cba', 'abc', (RewriteRule('ab', 'ba'),)))
    lab.step()
    assert lab.presentation.trace == ('ab -> ba',)
    lab.reset()
    assert lab.presentation.phase is Phase.IDLE and lab.presentation.trace == ()
    assert lab.presentation.s1 == '' and lab.presentation.s2 == ''
    lab.start(StartInput('def', 'fed', (RewriteRule('de', 'ed'),)))
    lab.step()
    assert lab.presentation.s1 == 'edf'
    assert lab.presentation.trace == ('de -> ed',)


def test_independent_sessions():
    a, b = (Lab(), Lab())
    a.start(StartInput('cba', 'abc', (RewriteRule('ab', 'ba'),)))
    b.start(StartInput('xyz', 'zyx', (RewriteRule('yz', 'zy'),)))
    a.step()
    assert b.presentation.s1 == 'xyz' and b.presentation.s2 == 'zyx'


def test_empty_rule_trace():
    lab = run('cba', 'abc', ())
    assert lab.presentation.s1 == 'cba' and lab.presentation.s2 == 'abc'
    assert lab.presentation.trace == ()


def test_parse_input_valid():
    for s1, s2, rules in [('cba', 'abc', 'ab->ba,cd->dc'), ('a', 'b', '')]:
        result = parse_input(s1, s2, rules)
        assert isinstance(result, StartInput)
        assert result.s1 == s1 and result.s2 == s2


def test_parse_input_invalid():
    for bad in ['ab', 'abc', 'a,b']:  # нет разделителя '->' в правиле
        try:
            parse_input('cba', 'abc', bad)
        except ValueError:
            assert True
        else:
            raise AssertionError('should fail')


def test_invalid_types():
    try:
        parse_input(100, 'abc', 'ab->ba')
    except ValueError:
        pass
    else:
        raise AssertionError('should fail')


def test_reset_clears_ticks():
    lab = Lab()
    lab.start(StartInput('cba', 'abc', (RewriteRule('ab', 'ba'),)))
    lab.step()
    assert lab.presentation.tick_count == 1
    lab.reset()
    assert lab.presentation.tick_count == 0
if __name__ == '__main__':
    import pytest
    raise SystemExit(pytest.main([__file__, '-q']))
