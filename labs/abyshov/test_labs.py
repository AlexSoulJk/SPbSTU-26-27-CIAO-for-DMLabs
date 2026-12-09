"""Проверки реальных CIAO Program/Runtime; запуск из корня репозитория."""
from __future__ import annotations

import math
import random
import unittest

from ciao import Runtime
from .euclidean_algorithm.contracts import StartInput as EuclidInput
from .euclidean_algorithm.headless_run import run_calculation as euclid
from .sieve_of_eratosthenes.contracts import StartInput as SieveInput
from .sieve_of_eratosthenes.headless_run import run_calculation as sieve
from .bubble_sort.contracts import StartInput as BubbleInput
from .bubble_sort.headless_run import run_calculation as bubble
from .bubble_sort.automatos import View, Controller
from .bubble_sort.program import build_program


def controller_ticks(result) -> int:
    return sum(event.object_name == "controller" and event.operation == "tick"
               for event in result.trace)


class LabTests(unittest.TestCase):
    def test_euclid(self):
        rng = random.Random(42)
        pairs = [(1, 1), (9, 3), (3, 9), (1071, 462), (34, 55), (999999, 1)]
        pairs += [(rng.randint(1, 10**6), rng.randint(1, 10**6)) for _ in range(30)]
        for a, b in pairs:
            with self.subTest(a=a, b=b):
                result = euclid(EuclidInput(a, b))
                f = result.frame
                self.assertEqual((f.a, f.b), (math.gcd(a, b), 0))
                self.assertEqual(f.tick_count, f.iterations + 1)
                self.assertEqual(f.tick_count, controller_ticks(result))
                old = (a, b)
                for step in result.frames[1:-1]:
                    self.assertEqual(step.previous, old)
                    self.assertEqual(step.r, old[0] % old[1])
                    self.assertEqual((step.a, step.b), (old[1], step.r))
                    old = (step.a, step.b)
                    self.assertEqual(math.gcd(*old), math.gcd(a, b))

    def test_sieve(self):
        for n in (2, 3, 4, 9, 25, 49, 50, 100, 300):
            with self.subTest(n=n):
                result = sieve(SieveInput(n))
                expected = tuple(x for x in range(2, n+1)
                                 if all(x % d for d in range(2, math.isqrt(x)+1)))
                f = result.frame
                self.assertEqual(f.primes, expected)
                self.assertEqual(f.B, frozenset())
                ticks = len(expected) + 1 + sum(max(0, n // x - x + 1) + 1 for x in expected)
                self.assertEqual(f.tick_count, ticks)
                self.assertEqual(f.tick_count, controller_ticks(result))
                for step in result.frames:
                    self.assertTrue(set(step.primes).isdisjoint(step.B))
                    if step.phase == "prime":
                        self.assertEqual(step.y, step.x**2)
                    if step.phase == "multiple":
                        self.assertEqual(step.removed % step.x, 0)
                        self.assertGreaterEqual(step.removed, step.x**2)
                        self.assertNotIn(step.removed, step.B)

    def test_bubble(self):
        rng = random.Random(17)
        arrays = [(), (1,), (0, 0, 0), (5, -2, 5, 0, 3), tuple(range(9)), tuple(range(8, -1, -1))]
        arrays += [tuple(rng.randint(-9, 9) for _ in range(n)) for n in range(1, 18)]
        for values in arrays:
            with self.subTest(values=values):
                result = bubble(BubbleInput(values))
                f = result.frame
                n = len(values)
                self.assertEqual(f.A, tuple(sorted(values)))
                self.assertEqual(f.comparisons, n * (n - 1) // 2)
                self.assertEqual(f.swaps, sum(x > y for i, x in enumerate(values) for y in values[i+1:]))
                self.assertEqual(f.tick_count, n*n + n - 1 if n else 1)
                self.assertEqual(f.tick_count, controller_ticks(result))
                for step in result.frames[1:-1]:
                    self.assertEqual(step.j, step.compared[0] + 1)
                    self.assertEqual(step.swapped, step.before[0] > step.before[1])
                    if step.i:
                        self.assertEqual(step.A[-step.i:], tuple(sorted(values))[-step.i:])

    def test_restart_and_duplicate_events(self):
        lab = build_program()
        runtime = Runtime(lab.program)
        for values in ((3, 2, 1), (), (1, 2), (-1, -9, 0)):
            request = BubbleInput(values)
            runtime.send(lab.view, View.start_clicked, request)
            runtime.send(lab.view, View.start_clicked, request)
            runtime.run()
            while runtime.snapshot(lab.view).state is View.s_result:
                runtime.send(lab.view, View.next_clicked)
                runtime.send(lab.view, View.next_clicked)
                runtime.run()
            self.assertIs(runtime.snapshot(lab.controller).state, Controller.completed)
            self.assertEqual(runtime.snapshot(lab.view).context.frame.A, tuple(sorted(values)))
            self.assertEqual(runtime.pending_messages, 0)

    def test_input_validation(self):
        for a, b in ((0, 1), (-1, 4), (1, 0), (True, 4)):
            with self.assertRaises(ValueError):
                EuclidInput(a, b)
        for n in (1, 0, -2, 2.5):
            with self.assertRaises(ValueError):
                SieveInput(n)
        with self.assertRaises(ValueError):
            BubbleInput((1, 2.5))


if __name__ == "__main__":
    unittest.main()
