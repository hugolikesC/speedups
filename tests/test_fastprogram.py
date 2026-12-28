"""Set SPEEDUPS_BUILD_FASTPROGRAM=1 to compile. Add SPEEDUPS_STRESS_FASTPROGRAM=1 for larger streams."""
import gc
from importlib import resources
from itertools import product
import os
from pathlib import Path
from random import Random
import sys
import sysconfig
from tempfile import TemporaryDirectory
from types import ModuleType
import unittest
from unittest.mock import patch
import weakref

from speedups.fastprogram import ProgramStats, build, load


SUPPORTED = (sys.implementation.name == "cpython" and sys.version_info >= (3, 10)
             and sys.platform in ("darwin", "linux")
             and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"))
REQUESTED = os.environ.get("SPEEDUPS_BUILD_FASTPROGRAM") == "1"
STRESS = os.environ.get("SPEEDUPS_STRESS_FASTPROGRAM") == "1"
NAME = "_fused" + (sysconfig.get_config_var("EXT_SUFFIX") or "")


def unexpected(*args, **kwargs):
    raise AssertionError("unexpected compiler, loader or user hook")


class BadInt(int):
    __index__ = __int__ = __eq__ = __lt__ = __hash__ = unexpected


class BadName(str):
    __eq__ = __len__ = __str__ = unexpected
    __hash__ = str.__hash__


class BadTuple(tuple):
    __len__ = __iter__ = __getitem__ = unexpected


class BadDict(dict):
    __len__ = __iter__ = __getitem__ = items = unexpected


def reference(items, state, score, post, k):
    if state is None:
        values = tuple(post(score(x)) for x in items)
    else:
        def read(field_name):
            return state[field_name]
        values = tuple(post(score(x, read)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


class SourceTests(unittest.TestCase):
    def test_resource_and_platform(self):
        self.assertTrue(resources.files("speedups").joinpath("fused.c").is_file())
        with patch.object(sys, "platform", "unsupported"):
            for method in (build, load):
                with self.assertRaises(RuntimeError):
                    method("output")

    @unittest.skipUnless(SUPPORTED, "requires regular CPython on macOS or Linux")
    def test_explicit_paths(self):
        with TemporaryDirectory() as tmp, patch("subprocess.run", side_effect=unexpected):
            root = Path(tmp)
            for name in ("_fused.py", "_fused.so", "_fused.abi3.so", NAME+".bak"):
                with self.assertRaises(ValueError):
                    load(root/name)
            with self.assertRaises(FileNotFoundError):
                load(root/NAME)
            (root/NAME).mkdir()
            with self.assertRaises(ValueError):
                load(root/NAME)
            with self.assertRaises(ValueError):
                build(root)


@unittest.skipUnless(SUPPORTED and REQUESTED, "set SPEEDUPS_BUILD_FASTPROGRAM=1 on supported CPython")
class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory(prefix="program tests ")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve() / "new build"
        cls.binary = build(cls.root)
        cls.make = staticmethod(load(cls.binary))

    def test_loader(self):
        self.assertEqual(self.binary, self.root/NAME)
        self.assertEqual(list(self.root.iterdir()), [self.binary])
        before = self.binary.read_bytes()
        with self.assertRaises(ValueError):
            build(self.root)
        self.assertEqual(before, self.binary.read_bytes())
        aliases = {s: ModuleType(s) for s in ("_fused", "speedups._fused")}
        paths = sys.path.copy()
        with (patch.dict(sys.modules, aliases), patch("subprocess.run", side_effect=unexpected),
              patch.object(resources, "files", side_effect=unexpected)):
            engines = [load(str(self.binary))(abs, int, None, None, 3) for _ in range(2)]
            gc.collect()
            for program in engines:
                self.assertEqual(program.apply((-5, 10), {}), (5, 10))
            self.assertIsNot(type(engines[0]._engine), type(engines[1]._engine))
            self.assertEqual(sys.path, paths)
            for name in aliases:
                self.assertIs(sys.modules[name], aliases[name])

    def test_typed_configuration(self):
        for bad in (None, BadInt(0), "callback", 1):
            with self.assertRaises(TypeError):
                self.make(bad, abs, None, None, 1)
            with self.assertRaises(TypeError):
                self.make(abs, bad, None, None, 1)
        for bad in ([], BadDict(), {1: 1}, {b"x": 1}, {BadName("x"): 1},
                    {"x": False}, {"x": BadInt(0)}, {"x": 1.0}, {"x": None}):
            with self.assertRaises(TypeError):
                self.make(abs, int, bad, None, 1)
        with self.assertRaises(ValueError):
            self.make(abs, int, {"": 0}, None, 1)
        for bad in (1.0, True, "1", BadInt(1)):
            with self.assertRaises(TypeError):
                self.make(abs, int, None, bad, 1)
            with self.assertRaises(TypeError):
                self.make(abs, int, None, None, bad)
        for bad in (-1, -(1 << 2000), 0, 1 << 2000):
            with self.assertRaises(ValueError):
                self.make(abs, int, None, bad, 1)
        for bad in (-1, -(1 << 2000)):
            with self.assertRaises(ValueError):
                self.make(abs, int, None, None, bad)
        engine = self.make(score=abs, post=int, initial=None, k=None, capacity=1 << 2000)
        self.assertEqual(engine.apply(items=(-1,), changes={}), (1,))
        with self.assertRaises(KeyError):
            engine.apply((), {"bad": 1})
        engine = self.make(lambda x, read: x, abs, {}, None, 3)
        self.assertEqual(engine.apply((-2, 2), {}), (2, 2))

    def test_full_prevalidation_and_private_fields(self):
        calls = []

        def score(x, read):
            calls.append(x)
            return x + read("one")

        source = {"one": 2}
        engine = self.make(score, int, source, 1, 3)
        source.clear()
        for bad in ([], BadTuple((0,)), (0, 1, False), (0, 1, BadInt(2)), (0, -3.0), ("x",)):
            with self.assertRaises(TypeError):
                engine.apply(bad, {})
        for bad in ([], BadDict(one=2), {"one": False}, {"one": BadInt(0)}, {BadName("one"): 1},
                    {"one": 50, 2: 0}):
            with self.assertRaises(TypeError):
                engine.apply((1,), bad)
        with self.assertRaises(ValueError):
            engine.apply((), {"one": 3})
        with self.assertRaises(ValueError):
            engine.apply((1,), {"": 3})
        with self.assertRaises(KeyError):
            engine.apply((1,), {"one": 5, "other": 2})
        self.assertEqual(calls, [])
        self.assertEqual(engine.stats, (0, 0, 0, "empty"))
        self.assertEqual(engine.apply((1, 2), {}), (1,))
        self.assertEqual(calls, [1, 2])

    def test_counts_and_eviction(self):
        for cap in (0, 2):
            item = self.make(lambda x: x % 3, lambda y: y*y, None, None, cap)
            self.assertEqual(item.stats, ProgramStats(0, 0, 0, "empty"))
            old = item.apply((4, 7, 1, 4, 2), {})
            self.assertEqual(old, (1, 1, 1, 1, 4))
            snap = item.stats
            self.assertEqual(snap, (5, 4, 2, "reuse") if cap else (5, 5, 5, "direct"))
            self.assertEqual(item.apply((1, 2, 4), {}), (1, 4, 1))
            self.assertEqual(item.stats, (3, 1, 0, "reuse") if cap else (3, 3, 3, "direct"))
            self.assertEqual(item.apply((2, 4, 1), {}), (4, 1, 1))
            self.assertEqual(item.stats.evaluations, 1 if cap else 3)
            self.assertEqual(item.apply((), {}), ())
            self.assertEqual(item.stats, (0, 0, 0, "reuse" if cap else "direct"))
            self.assertIsNone(item.clear())
            self.assertEqual(item.stats, (0, 0, 0, "empty"))
            self.assertEqual(snap.inputs, 5)
            self.assertEqual(old, (1, 1, 1, 1, 4))

    def test_fields_have_fixed_nonempty_names(self):
        for cap in (0, 2):
            plain = self.make(int, abs, None, None, cap)
            for changes, error in (({"x": 1}, KeyError), ({"": 1}, ValueError), ({1: 1}, TypeError)):
                with self.assertRaises(error):
                    plain.apply((), changes)
            watched = self.make(lambda x, read: x+read("\ud800\0"), abs, {"\ud800\0": 5}, None, cap)
            for changes, error in (({"\ud800\0": 0, "": 2}, ValueError),
                                   ({"\ud800\0": 0, "absent": 2}, KeyError)):
                with self.assertRaises(error):
                    watched.apply((0,), changes)
            self.assertEqual(watched.apply((0,), {}), (5,))

    def test_conditional_dependencies_and_silent_edits(self):
        def score(x, read):
            if x == 0:
                return 99
            if x == 1:
                return read("a") + read(field_name="a")
            if x == 2:
                return read("b") if read("gate") else read("a")
            return read("b")

        state = {"a": 11, "b": 17, "gate": 0, "unused": 3}
        item = self.make(score, abs, state, None, 16)
        keys = (0, 1, 2, 3, 2)
        for changes, evaluations, downstream in (
            ({}, 4, 4), ({"unused": 4, "a": 11}, 0, 0), ({"b": 11}, 1, 0),
            ({"gate": 1}, 1, 0), ({"a": 55}, 1, 1), ({"b": 19}, 2, 1),
        ):
            state.update(changes)
            self.assertEqual(item.apply(keys, changes), reference(keys, state, score, abs, None))
            self.assertEqual(item.stats, (5, evaluations, downstream, "reuse"))
        self.assertEqual(item.apply((), {"gate": 0, "a": 11}), ())
        self.assertEqual(item.apply(keys, {}), (99, 22, 11, 19, 11))
        self.assertEqual(item.stats, (5, 2, 0, "reuse"))
        item.clear()
        self.assertEqual(item.apply(keys, {}), (99, 22, 11, 19, 11))
        self.assertEqual(item.stats, (5, 4, 4, "reuse"))

    def test_exact_replay_checks_before_equality(self):
        wide = 1 << 2119
        initial = {"enabled": 1, "offset": wide}
        keys = (1, wide, 0, -wide)

        def score(x, read):
            return x+read("offset") if read("enabled") else -x

        for k in (None, 1, 4):
            engine = self.make(score, int, initial, k, 4)
            saved = engine.apply(keys, {})
            same = tuple(x+0 for x in keys)
            self.assertEqual(engine.apply(same, {"offset": wide+0}), saved)
            self.assertEqual(engine.stats, (4, 0, 0, "replay"))
            for bad in (True, 1.0, BadInt(1)):
                with self.assertRaises(TypeError):
                    engine.apply((bad, *keys[1:]), {})
                with self.assertRaises(TypeError):
                    engine.apply(keys, {"offset": 0, "enabled": bad})
            with self.assertRaises(TypeError):
                engine.apply(BadTuple(keys), {})
            self.assertEqual(engine.apply(keys, {}), saved)
            self.assertEqual(engine.stats.strategy, "replay")
            enabled = {"offset": wide, "enabled": 0}
            current = reference(keys, enabled, score, int, k)
            self.assertEqual(engine.apply(keys, {"enabled": 0}), current)
            self.assertEqual(engine.stats.evaluations, len(keys))
            self.assertEqual(saved, reference(keys, initial, score, int, k))
            self.assertEqual(engine.apply(keys, {}), current)
            self.assertEqual(engine.stats.strategy, "replay")
            engine.clear()
            self.assertEqual(engine.apply(keys, {}), current)
            self.assertEqual(engine.stats.evaluations, len(keys))

        # Adding 2 evicts a current hit, 0. Do not retain an extra source
        # key outside the two-entry cache by saving that ordered frame.
        item = self.make(int, abs, None, None, 2)
        for frame in ((0, 1), (0, 2), (0, 2)):
            self.assertEqual(item.apply(frame, {}), frame)
            self.assertEqual(item.stats.strategy, "reuse")
        self.assertEqual(item.stats.evaluations, 1)
        for _ in range(2):
            item.apply((0, 0, 0), {})
            self.assertEqual(item.stats.strategy, "reuse")

    def test_ranks_and_integer_collisions(self):
        p = sys.hash_info.modulus
        huge = 1 << 4000
        wide = (-huge, -huge+1, huge-2, huge, 0, 0, 0, p, -p, p*2, p*3, 1 << 63, -(1 << 63))
        for cap in (0, 1, 3, 17):
            for k in (1, 2, 4):
                item = self.make(int, int, None, k, cap)
                for keys in product((-1, 0, 1), repeat=4):
                    self.assertEqual(item.apply(keys, {}), reference(keys, None, int, int, k))
            for k in (None, 1, 2, 12, 13):
                item = self.make(int, lambda raw: -raw, None, k, cap)
                for keys in (wide, wide[::-1], wide*7, tuple(x+0 for x in wide), (huge,)*33):
                    self.assertEqual(item.apply(keys, {}), reference(keys, None, int, lambda x: -x, k))

    def test_late_failure_rolls_back_even_when_ranked(self):
        # The final item cannot win. It still must be evaluated and checked.
        fields = {str(i): 0 for i in range(67)}
        changes = {k: 3 for k in fields}

        def broken():
            if failure is TypeError:
                return BadInt(2)
            if failure is RuntimeError:
                return next(iter(()))
            raise failure()

        def score(x, read):
            if active == "score" and x < 0:
                return broken()
            return x if x == 101 else x + read("0") + read("66")

        def post(v):
            if active == "post" and v < 0:
                return broken()
            return v

        for k, cap, active, failure in product((None, 1), (0, 32), ("score", "post"),
                                               (TypeError, KeyboardInterrupt, ValueError, RuntimeError)):
            with self.subTest(k=k, capacity=cap, stage=active, error=failure):
                item = self.make(score, post, fields, k, cap)
                held = item.apply((100, 50), {})
                before = item.stats
                with self.assertRaises(failure):
                    item.apply((100, 101, -999), changes)
                self.assertEqual(item.stats, before)
                self.assertEqual(item.apply((100, 50), {}), held)
                self.assertEqual(item.stats.evaluations, 0 if cap else 2)
                self.assertEqual(item.apply((101, 100), {}), (101, 100) if k is None else (0,))
                self.assertEqual(held, (100, 50) if k is None else (0,))

    def test_reader_lifetime_and_reentry(self):
        handles = []

        def score(x, read):
            for expired in handles:
                with self.assertRaises(RuntimeError):
                    expired("x")
            handles.append(read)
            with self.assertRaises(RuntimeError):
                item.apply((3,), {})
            with self.assertRaises(RuntimeError):
                item.clear()
            if x < 0:
                raise ArithmeticError
            return x + read("x")

        def post(x):
            with self.assertRaises(RuntimeError):
                handles[-1]("x")
            return x

        item = self.make(score, post, {"x": 4}, None, 8)
        self.assertEqual(item.apply((1, 2), {}), (5, 6))
        with self.assertRaises(ArithmeticError):
            item.apply((-1,), {"x": 100})
        self.assertEqual(item.apply((3,), {}), (7,))
        owner = weakref.ref(item)
        del item
        gc.collect()
        self.assertIsNone(owner())
        for read in handles:
            with self.assertRaises(RuntimeError):
                read("x")

    def test_reader_errors(self):
        def suppress(x, read):
            try:
                read("unknown")
            except KeyError:
                return 0

        for score, error in ((lambda x, r: r(""), ValueError), (lambda x, r: r(None), TypeError),
                             (lambda x, r: r("other"), KeyError), (lambda x, r: r(), TypeError),
                             (lambda x, r: r(BadName("real")), TypeError),
                             (lambda x, r: r("a", "b"), TypeError),
                             (lambda x, r: r(x="real"), TypeError), (suppress, RuntimeError)):
            for cap in (0, 5):
                item = self.make(score, int, {"real": 1}, None, cap)
                with self.assertRaises(error):
                    item.apply((1,), {"real": 100})
                self.assertEqual(item.stats.strategy, "empty")

    def test_bad_callback_results(self):
        for invalid in (None, True, False, 1.25, "not-an-int", BadInt(2), (), b"1"):
            for cap, mode in product((0, 1), ("score", "post")):
                score = (lambda x: invalid) if mode == "score" else int
                post = (lambda y: invalid) if mode == "post" else int
                item = self.make(score, post, None, 1, cap)
                with self.assertRaises(TypeError):
                    item.apply((1, 2), {})
                self.assertEqual(item.stats, (0, 0, 0, "empty"))

    def test_reference_release(self):
        wide = 1 << 4096
        for target in ("source", "post", "dependency"):
            if target == "source":
                item = self.make(lambda x: 5, int, None, None, 2)
            elif target == "post":
                item = self.make(lambda x: wide if x == 0 else 5, lambda y: y % 3, None, None, 2)
            else:
                item = self.make(lambda x, read: read("a") % 3, int, {"a": 5}, None, 2)
            old = sys.getrefcount(wide)
            if target == "source":
                item.apply((wide,), {})
            elif target == "post":
                item.apply((0,), {})
            else:
                item.apply((0,), {"a": wide})
                item.apply((), {"a": 5})
            self.assertGreater(sys.getrefcount(wide), old)
            item.clear()
            self.assertEqual(sys.getrefcount(wide), old)

        old = sys.getrefcount(wide)
        item = self.make(int, int, None, None, 2)
        item.apply((wide,), {})
        self.assertGreater(sys.getrefcount(wide), old)
        item.apply((1,), {})
        item.apply((2,), {})
        self.assertEqual(sys.getrefcount(wide), old)
        item = self.make(lambda x, read: read("v") % 8, int, {"v": wide}, None, 1)
        item.apply((7,), {})
        item.apply((7,), {"v": 4})
        self.assertEqual(sys.getrefcount(wide), old)

        for stage in ("score", "post"):
            def callback(x):
                if x < 0:
                    raise ValueError
                return wide

            def other(x):
                return x

            f, g = (callback, other) if stage == "score" else (other, callback)
            item = self.make(f, g, None, None, 3)
            baseline = sys.getrefcount(wide)
            for _ in range(100):
                with self.assertRaises(ValueError):
                    item.apply((100, 101, -1), {})
                item.clear()
            self.assertEqual(sys.getrefcount(wide), baseline)

    def test_cycles_and_private_type_lifetime(self):
        class Calculation:
            def score(self, x, read):
                return x + read("extra")

            def post(self, value):
                return value*3

        def cycle():
            callback = Calculation()
            stream = self.make(callback.score, callback.post, {"extra": 7}, 1, 16)
            callback.owner = stream
            self.assertEqual(stream.apply((7, 2), {}), (0,))
            return weakref.ref(callback), weakref.ref(stream)

        refs = [ref for _ in range(35) for ref in cycle()]
        gc.collect()
        self.assertTrue(all(ref() is None for ref in refs))

        def types():
            saved = []
            engine = self.make(lambda x, r: saved.append(r) or x, int, {}, None, 1)
            engine.apply((0,), {})
            return type(engine._engine), type(saved.pop())

        engine_type, reader_type = types()
        gc.collect()
        baseline = sys.getrefcount(engine_type), sys.getrefcount(reader_type)
        for _ in range(100):
            types()
            with self.assertRaises(TypeError):
                self.make(abs, int, {"a": 3, "b": True}, None, 1)
        gc.collect()
        self.assertEqual((sys.getrefcount(engine_type), sys.getrefcount(reader_type)), baseline)

    def mixed(self, n, k, capacity, watched, seed, rounds):
        rng = Random(seed)
        huge = 1 << 311
        names = ("gate", "\0", "left\0right", "\ud800", "文", "🔍") + tuple(f"x{i}" for i in range(275))
        state = dict.fromkeys(names, 1) if watched else None
        callbacks = [0, 0]

        def plain(x):
            return x if x % 7 == 0 else (x % 23) - 11

        def tracked(x, read):
            if x % 5 == 0:
                return x
            gate = read("gate")
            field = names[(gate + x) % len(names)]
            a = read(field)
            b = read(names[(a + x) % len(names)]) if a & 1 else read(field)
            return plain(x) - b + a if x & 1 else a - b

        def finish(y):
            return -y if y % 9 == 0 else (y % 11 - 5)*huge

        score = tracked if watched else plain

        def count_score(*args):
            callbacks[0] += 1
            return score(*args)

        def count_post(raw):
            callbacks[1] += 1
            return finish(raw)

        engine = self.make(count_score, count_post, state, k, capacity)
        pool = tuple(range(-7, 32)) + (huge, -huge, huge+1, 0, 0, 1)
        results = []
        previous = None
        for step in range(rounds):
            size = (0, 1, 31, 32, 33, n, n+1, 2, n//2)[step%9]
            size = max(k or 0, size)
            if step % 6 == 0:
                keys = tuple(range(step-size//2, step-size//2+size))
            else:
                keys = tuple(rng.choices(pool, k=size))
            before = tuple(keys)
            changes = {}
            if watched:
                changed = (0, 1, 0, 2, 3, 31, 32, 33, len(names))[step%9]
                for name in rng.sample(names, changed):
                    changes[name] = rng.choice((state[name]+0, step, -step, huge+step))
                if step % 7 == 0:
                    changes["gate"] = step
                state.update(changes)
            original = changes.copy()
            callbacks[:] = (0, 0)
            expected = reference(keys, state, score, finish, k)
            reply = engine.apply(keys, changes)
            self.assertIs(type(reply), tuple)
            self.assertTrue(all(type(x) is int for x in reply))
            self.assertEqual(reply, expected)
            self.assertEqual((keys, changes), (before, original))
            if engine.stats.strategy == "replay":
                self.assertTrue(0 < size <= capacity)
                self.assertEqual((keys, state), previous)
                self.assertEqual(engine.stats, (size, 0, 0, "replay"))
                self.assertEqual(callbacks, [0, 0])
            else:
                self.assertEqual(engine.stats, (size, *callbacks, "reuse" if capacity else "direct"))
            if capacity:
                self.assertLessEqual(callbacks[0], len(set(keys)))
                self.assertLessEqual(callbacks[1], callbacks[0])
            else:
                self.assertEqual(callbacks, [size, size])
            results.append((reply, expected))
            previous = keys, state and state.copy()
            if step % 19 == 18:
                engine.clear()
                previous = None
        del engine
        for reply, expected in results:
            self.assertEqual(reply, expected)

    def test_seeded_programs(self):
        for watched, k, capacity in product((False, True), (None, 1, 3, 33), (0, 1, 3, 31, 64)):
            with self.subTest(watched=watched, k=k, capacity=capacity):
                self.mixed(103, k, capacity, watched, 9031, 42)

    @unittest.skipUnless(STRESS, "set SPEEDUPS_STRESS_FASTPROGRAM=1 for longer runs")
    def test_stress(self):
        for watched in (False, True):
            for n, k, cap in ((1025, None, 7), (4096, 1, 4096), (2049, 257, 99),
                              (128, 128, 10000), (1024, 1023, 0), (1357, 97, 1)):
                self.mixed(n, k, cap, watched, 991+cap, 72)


if __name__ == "__main__":
    unittest.main()
