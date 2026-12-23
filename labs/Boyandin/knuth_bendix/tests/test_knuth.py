import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
from controller import KnuthBendixController, Context, StartInput, RewriteRule, Phase, Snapshot
from view import KnuthBendixView, ViewContext
from program import build_program
from ciao import Runtime

class Lab:

    def __init__(self):
        self.lab = build_program()
        self.runtime = Runtime(self.lab.program)
        self._empty = Snapshot('', '', (), Phase.IDLE)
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
        return type('Presentation', (), {'s1': data.s1 if data is not None else self._empty.s1, 's2': data.s2 if data is not None else self._empty.s2, 'trace': data.trace if data is not None else self._empty.trace, 'phase': data.phase if data is not None else self._empty.phase, 'can_step': data.phase in (Phase.RUNNING, Phase.IDLE), 'can_start': data.phase is Phase.IDLE, 'can_reset': data.phase in (Phase.RUNNING, Phase.COMPLETED)})()

def run(s1, s2, rules):
    lab = Lab()
    lab.start(StartInput(s1, s2, rules))
    for _ in range(100):
        if lab.presentation.phase is Phase.COMPLETED:
            break
        lab.step()
    return lab

def test_rule_application():
    lab = Lab()
    lab.start(StartInput('cba', 'abc', (RewriteRule('ab', 'ba'), RewriteRule('bc', 'cb'))))
    assert lab.presentation.s1 == 'cba' and lab.presentation.s2 == 'abc'
    lab.step()
    assert lab.presentation.s1 == 'cba' and lab.presentation.s2 == 'bac'
    assert lab.presentation.trace == ('ab -> ba',)
    lab.step()
    assert lab.presentation.s1 == 'cba' and lab.presentation.s2 == 'bac'
    assert lab.presentation.trace == ('ab -> ba',)

def test_intermediate_values():
    lab = Lab()
    lab.start(StartInput('cba', 'abc', (RewriteRule('ab', 'ba'),)))
    assert lab.presentation.s1 == 'cba' and lab.presentation.s2 == 'abc'
    for step, s2 in [('step 1', 'bac')]:
        lab.step()
        assert lab.presentation.s2 == s2
    assert lab.presentation.trace == ('ab -> ba',)

def test_identical_strings():
    lab = Lab()
    lab.start(StartInput('abc', 'abc', (RewriteRule('ab', 'ba'),)))
    assert lab.presentation.s1 == 'abc' and lab.presentation.s2 == 'abc'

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
    lab = Lab()
    lab.start(StartInput('cba', 'abc', ()))
    lab.step()
    assert lab.presentation.s1 == 'cba' and lab.presentation.s2 == 'abc'
    assert lab.presentation.trace == ()
if __name__ == '__main__':
    import pytest
    raise SystemExit(pytest.main([__file__, '-q']))