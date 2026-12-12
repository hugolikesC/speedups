import unittest
import weakref

from speedups.nested import NestedQueries


LIMIT = 10**18


class NestedTests(unittest.TestCase):
    def test_changing_dependencies_and_clear(self):
        calls = []

        def compute(q, read, ask):
            calls.append(q)
            return read(q) if q < 3 else ask(ask(2))

        for trusted in (False, True):
            engine = NestedQueries((7, 7, 0), 4, compute, trusted=trusted)
            saved = engine.apply({}, (0, 3, 3))
            self.assertEqual(saved, (7, 7, 7))
            self.assertEqual(engine.apply({2: 1}, (3,)), (7,))
            edits = {1: b'now'}
            self.assertEqual(engine.apply(edits, ()), ())
            edits[1] = None
            self.assertEqual(engine.apply({}, (3, 0, 3)), (b'now', 7, b'now'))
            calls.clear()
            engine.apply({}, (3,))
            self.assertEqual(calls, [])
            engine.apply({1: 'later'}, ())
            engine.clear()
            engine.clear()
            self.assertEqual(engine.apply({}, (3,)), ('later',))
            self.assertIn(3, calls)
            self.assertEqual(saved, (7, 7, 7))
            empty = NestedQueries((), 0, compute, trusted=trusted)
            self.assertEqual(empty.apply({}, ()), ())

    def test_broad_changes_and_folded_bits(self):
        slots = (*range(8), 1024, 1025)

        def compute(q, read, ask):
            if q < 10:
                return read(slots[q])
            if q == 10:
                return ask(8) if ask(7) else ask(0)
            return ask(9) if q == 11 else None

        roots = tuple(range(13))
        steps = [
            ({}, roots), ({i: i for i in range(2, 8)}, roots),
            ({1024: 'a'}, ()), ({1: b'b'}, ()), ({1025: None}, roots),
            ({0: -LIMIT}, roots),
        ]
        steps.extend(({i: n - i for i in range(8)}, roots) for n in range(55))
        steps.extend(({1: n}, (12,)) for n in range(20))
        steps.append(({1024: b'a', 1025: LIMIT}, roots))
        for trusted in (False, True):
            values = [0] * 1026
            engine = NestedQueries(tuple(values), 13, compute, trusted=trusted)
            for edits, requests in steps:
                for i, value in edits.items():
                    values[i] = value
                raw = tuple(values[i] for i in slots)
                expected = raw + (raw[8] if raw[7] else raw[0], raw[9], None)
                self.assertEqual(engine.apply(edits, requests), tuple(expected[q] for q in requests))

    def test_constructor(self):
        class Derived(int):
            pass

        for trusted in (False, True):
            for initial, count in [([], 0), ((), False), ((True,), 0), ((Derived(1),), 1)]:
                with self.assertRaises(TypeError):
                    NestedQueries(initial, count, repr, trusted=trusted)
            for initial, count in [((LIMIT + 1,), 0), ((-LIMIT - 1,), 1), ((), -1)]:
                with self.assertRaises(ValueError):
                    NestedQueries(initial, count, repr, trusted=trusted)
        with self.assertRaises(TypeError):
            NestedQueries((), 1, None)
        with self.assertRaises(TypeError):
            NestedQueries((), 1, repr, trusted=1)

    def test_validation_precedes_edits(self):
        engine = NestedQueries((LIMIT, -LIMIT), 2, lambda q, read, ask: read(q))
        for edits, requests, error in [
            ([], (), TypeError), ({0: 1}, [0], TypeError),
            ({0: 1, 1: False}, (), TypeError), ({True: 1}, (), TypeError),
            ({0: 1, 1: LIMIT + 1}, (), ValueError), ({0: 1}, (False,), TypeError),
            ({0: 1, -1: 'x'}, (), IndexError), ({0: 1, 2: None}, (), IndexError),
            ({0: 1}, (0, -1), IndexError), ({0: 1}, (0, 2), IndexError),
        ]:
            with self.assertRaises(error):
                engine.apply(edits, requests)
            self.assertEqual(engine.apply({}, (0, 1)), (LIMIT, -LIMIT))

    def test_callback_validation(self):
        for action, error in [
            (lambda r, a: r(True), TypeError), (lambda r, a: r(-1), IndexError),
            (lambda r, a: r(2), IndexError), (lambda r, a: a(False), TypeError),
            (lambda r, a: a(-1), IndexError), (lambda r, a: a(3), IndexError),
            (lambda r, a: a(1), ValueError), (lambda r, a: a(2), ValueError),
            (lambda r, a: True, TypeError), (lambda r, a: 1.0, TypeError),
            (lambda r, a: LIMIT + 1, ValueError),
        ]:
            def compute(q, read, ask):
                if q == 0:
                    return read(0)
                return action(read, ask) if read(1) else ask(0)

            engine = NestedQueries((0, 0), 3, compute)
            self.assertEqual(engine.apply({}, (1,)), (0,))
            with self.assertRaises(error):
                engine.apply({0: 9, 1: 1}, (1,))
            self.assertEqual(engine.apply({}, (0, 0)), (9, 9))
            self.assertEqual(engine.apply({1: 0}, (1,)), (9,))

    def test_suppressed_error(self):
        def compute(q, read, ask):
            try:
                return ask(q)
            except ValueError:
                return 0

        with self.assertRaises(RuntimeError):
            NestedQueries((), 1, compute).apply({}, (0,))

    def test_live_depth_including_already_cached_children(self):
        def compute(q, read, ask):
            if q == 0 or q == 12 and read(1):
                return read(0)
            return ask(q - 1)

        engine = NestedQueries(('x', 0), 25, compute)
        self.assertEqual(engine.apply({}, (23,)), ('x',))
        for requests in [(24,), tuple(range(25)), (24,)]:
            with self.assertRaises(ValueError):
                engine.apply({}, requests)
        self.assertEqual(engine.apply({1: 1}, (24,)), ('x',))
        with self.assertRaises(ValueError):
            engine.apply({1: 0}, (23, 24))

    def test_failed_computation_keeps_edits(self):
        class Interrupted(BaseException):
            pass

        def compute(q, read, ask):
            if q < 8:
                return read(q)
            result = ask(0)
            if read(7) == 99:
                raise Interrupted
            return result

        for trusted in (False, True):
            for width in (1, 8):
                engine = NestedQueries((0,) * 8, 9, compute, trusted=trusted)
                engine.apply({}, tuple(range(9)))
                edits = {i: i + 1 for i in range(width)}
                edits[7] = 99
                with self.assertRaises(Interrupted):
                    engine.apply(edits, (0, 8))
                self.assertEqual(engine.apply({}, (7, 0)), (99, 1))
                self.assertEqual(engine.apply({7: 0}, (8,)), (1,))

    def test_no_reentry(self):
        def compute(q, read, ask):
            if read(0) == 1:
                ref().clear()
            if read(0) == 2:
                ref().apply({}, ())
            return read(0)

        for trusted in (False, True):
            engine = NestedQueries((0,), 1, compute, trusted=trusted)
            ref = weakref.ref(engine)
            for action in (1, 2):
                with self.assertRaises(RuntimeError):
                    engine.apply({0: action}, (0,))
                self.assertEqual(engine.apply({0: 0}, (0,)), (0,))
