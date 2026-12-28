"""Set SPEEDUPS_BUILD_FASTTOP=1 for native tests. Add SPEEDUPS_STRESS_FASTTOP=1 for longer checks."""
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

from speedups.fasttop import build, load
from speedups.ranking import TopK


SUPPORTED = (sys.implementation.name == "cpython" and sys.version_info >= (3, 10)
             and sys.platform in ("darwin", "linux")
             and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"))
REQUESTED = os.environ.get("SPEEDUPS_BUILD_FASTTOP") == "1"
STRESS = os.environ.get("SPEEDUPS_STRESS_FASTTOP") == "1"
NAME = "_fasttop" + (sysconfig.get_config_var("EXT_SUFFIX") or "")
MODES = ((), ("front",), ("rebuild",), ("order",))


def unexpected(*args):
    raise AssertionError("validation invoked user code")


class BadTuple(tuple):
    __bool__ = __len__ = __iter__ = __getitem__ = unexpected


class BadInt(int):
    __eq__ = __lt__ = __index__ = __int__ = __hash__ = unexpected


class BadMode(str):
    __eq__ = __hash__ = __str__ = unexpected


def leaders(scores, k):
    # The stable sort keeps ID order even when all scores tie.
    return tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])


class SourceTests(unittest.TestCase):
    def test_resource_and_platform(self):
        self.assertTrue(resources.files("speedups").joinpath("top.c").is_file())
        with patch.object(sys, "platform", "unsupported"):
            with self.assertRaises(RuntimeError):
                build("output")
            with self.assertRaises(RuntimeError):
                load("output")

    @unittest.skipUnless(SUPPORTED, "requires regular CPython on macOS or Linux")
    def test_explicit_paths(self):
        with TemporaryDirectory() as tmp, patch("subprocess.run", side_effect=unexpected):
            path = Path(tmp) / NAME
            for name in ("_fasttop.so", "_fasttop.py", "_fasttop.abi3.so", NAME + ".bak"):
                with self.assertRaises(ValueError):
                    load(path.with_name(name))
            with self.assertRaises(FileNotFoundError):
                load(path)
            path.mkdir()
            with self.assertRaises(ValueError):
                load(path)
            with self.assertRaises(ValueError):
                build(tmp)


@unittest.skipUnless(SUPPORTED and REQUESTED, "set SPEEDUPS_BUILD_FASTTOP=1 on supported CPython")
class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory(prefix="rank tests ")
        cls.addClassCleanup(folder.cleanup)
        cls.directory = Path(folder.name).resolve() / "output with spaces"
        cls.binary = build(cls.directory)
        cls.make = staticmethod(load(cls.binary))

    def test_loader(self):
        self.assertEqual(self.binary, self.directory / NAME)
        self.assertEqual(list(self.directory.iterdir()), [self.binary])
        saved = self.binary.read_bytes()
        with self.assertRaises(ValueError):
            build(self.directory)
        self.assertEqual(saved, self.binary.read_bytes())
        aliases = {s: ModuleType(s) for s in ("_fasttop", "speedups._fasttop")}
        paths = sys.path.copy()
        with (patch.dict(sys.modules, aliases), patch("subprocess.run", side_effect=unexpected),
              patch.object(resources, "files", side_effect=unexpected)):
            for _ in range(2):
                self.assertEqual(load(str(self.binary))((7, 7, 4), 2).apply(()), (0, 1))
            self.assertEqual(sys.path, paths)
            for s in aliases:
                self.assertIs(sys.modules[s], aliases[s])

    def assert_ids(self, got, expected):
        self.assertIs(type(got), tuple)
        self.assertTrue(all(type(i) is int for i in got))
        self.assertEqual(got, expected)

    def replay(self, initial, k, batches):
        engines = [self.make(initial, k, *args) for args in MODES]
        scores, saved = list(initial), []
        for step, changes in enumerate(batches):
            for i, value in changes:
                scores[i] = value
            expected = leaders(scores, k)
            for args, engine in zip(MODES, engines):
                with self.subTest(n=len(scores), k=k, step=step, mode=args):
                    reply = engine.apply(changes)
                    self.assert_ids(reply, expected)
                    self.assert_ids(engine.apply(changes[::-1]), expected)
                    self.assert_ids(engine.apply(()), expected)
                    saved.append((reply, expected))
        del engine, engines
        for reply, expected in saved:
            self.assertEqual(reply, expected)

    def test_constructor_and_mode(self):
        bad = [([], 1), (BadTuple((1,)), 1), ((BadInt(1),), 1), ((1, True), 1),
               ((None,), 0), ((), 1), ((), None), ((1, 1.5), 1), ((2, "4"), 1)]
        bad.extend(((1,), k) for k in (0, -1, 2, 1 << 300, -1 << 300, 1.0, False, BadInt(1)))
        for initial, k in bad:
            with self.assertRaises((TypeError, ValueError)) as exc:
                TopK(initial, k)
            for args in MODES:
                with self.assertRaises(type(exc.exception)) as got:
                    self.make(initial, k, *args)
                self.assertIs(type(got.exception), type(exc.exception))
        for mode in (BadMode("front"), b"front", None, False):
            with self.assertRaises(TypeError):
                self.make((0,), 1, mode)
        for mode in ("", "FRONT", "order\0other", "rebuild ", "front\ud800"):
            with self.assertRaises(ValueError):
                self.make((0,), 1, mode)

    def test_rejection_is_atomic(self):
        n, k = 301, 5
        huge = 1 << 400
        scores = tuple(range(n))
        changes = ((0, huge), (300, -huge), (258, huge))
        duplicate = (int("258"), 7)
        bad = [None, [], BadTuple(()), (BadTuple((0, 1)),), ([0, 1],),
               ((BadInt(2), 0),), ((0, BadInt(2)),), ((True, 1),), ((0, False),),
               ((0.0, 2),), ((0, 2.0),), ((0, None),), ((n, None),),
               ((n, 5),), ((-1, 5),), ((huge, 0),), ((-huge, 0),), ((),), ((0,),),
               ((0, 2, 4),), (duplicate,), (duplicate, (None, 1))]
        bad.extend((changes + tuple((i, 1) for i in range(1, 258)) + (duplicate,),
                    tuple(enumerate(scores)) + ((2, False),)))
        for args in MODES:
            reference, engine = TopK(scores, k), self.make(scores, k, *args)
            with self.assertRaises(ValueError):
                engine.apply(changes + (duplicate,))
            old = engine.apply(())
            self.assert_ids(old, leaders(scores, k))
            for j, tail in enumerate(bad):
                update = changes + tail if type(tail) is tuple else tail
                with self.subTest(mode=args, case=j):
                    with self.assertRaises((TypeError, ValueError)) as exc:
                        reference.apply(update)
                    with self.assertRaises(type(exc.exception)) as got:
                        engine.apply(update)
                    self.assertIs(type(got.exception), type(exc.exception))
                    self.assert_ids(engine.apply(()), old)
            # Reveal ranks below the visible cutoff after a rejected suffix.
            with self.assertRaises(ValueError):
                engine.apply(((1, -huge), (257, 0), (n, 3)))
            reveal = tuple((i, -1) for i in range(2, n) if i != 257)
            for update in (reveal, changes, (), tuple(enumerate(scores))):
                self.assert_ids(engine.apply(update), reference.apply(update))
            self.assertEqual(old, leaders(scores, k))

    def test_failed_wide_batch_below_cutoff(self):
        # A visible top-k alone cannot verify rollback. Sweep the untouched
        # scores into view, one group at a time, after a late duplicate.
        n, k = 517, 17
        initial = tuple((1 << 257) - i for i in range(n))
        edits = tuple((i, -(1 << 257) + i) for i in range(k, n))
        for args in MODES:
            engine = self.make(initial, k, *args)
            self.assert_ids(engine.apply(()), tuple(range(k)))
            with self.assertRaises(ValueError):
                engine.apply(edits + ((int("512"), 0),))
            for start in range(k, n, k):
                drop = tuple((i, -1 << 300) for i in range(start - k, start))
                stop = min(start + k, n)
                expected = tuple(range(start, stop)) + tuple(range(k - stop + start))
                self.assert_ids(engine.apply(drop), expected)
            self.assert_ids(engine.apply(edits), tuple(range(n - 1, n - k - 1, -1)))

    def test_small_transitions(self):
        for k in range(1, 4):
            for initial in product((-1, 1), repeat=3):
                batches = [tuple((i, x) for i, x in enumerate(row) if x is not None)
                           for row in product((None, -1, 0, 1), repeat=3)]
                self.replay(initial, k, batches)

    def test_exact_signed_boundaries(self):
        scores = tuple(sign * (1 << bits) + offset for bits in (31, 63, 64, 127, 2048, 20000)
                       for sign in (-1, 1) for offset in (-1, 0, 1)) + (-1, 0, 1)
        for k in (1, 3, len(scores) - 1, len(scores)):
            self.replay(scores, k, [tuple(enumerate(scores[::-1])),
                                    tuple((i, -(1 << 63)) for i in range(len(scores))),
                                    ((9, -(1 << 63) - 1), (12, -(1 << 63) + 1)),
                                    tuple(enumerate(scores)), ((38, 1 << 20001),)])
        self.replay((0,), 1, [((0, v),) for v in scores])

    def test_growth_ties_demotion_and_refill(self):
        # Push many equal challengers above the initial floor and remove them
        # in the opposite order. Move the old boundary itself along the way.
        initial = (0,) * 1025
        for k in (1, 15, 17, 32):
            edge = k + min(64, max(k, 8)) - 1
            updates = [(), ((0, -1), (edge, -2)), ((edge, 0), (1024, 0))]
            updates.extend(((i, 1),) for i in range(271, 120, -1))
            updates.extend(((i, -1),) for i in range(121, 272))
            updates.extend([((0, 0), (edge, -3)), ((1024, 1), (0, 1)), ((0, -2),)])
            self.replay(initial, k, updates)

    def test_wide_floor_outlives_its_owner(self):
        # Front keeps a score cutoff separate from its owner. Use fresh wide
        # objects, move that ID and probe the old floor before any refill.
        n = 769
        for k in (1, 7, 8, 9, 63, 64, 65, 257):
            reserve = min(64, max(k, 8))
            edge = k + reserve - 1
            for base in (1 << 1024, -1 << 1024):
                for args in MODES:
                    scores = [base + edge - i for i in range(n)]
                    engine = self.make(tuple(value + 0 for value in scores), k, *args)
                    held = engine.apply(())
                    for i, value in ((edge, 0 if base > 0 else base - n),
                                     (n - 1, base), (0, base), (edge, base - 1),
                                     (n - 2, base + 1), (n - 1, base + n)):
                        scores[i] = value
                        self.assert_ids(engine.apply(((i, value + 0),)), leaders(scores, k))
                    for width in (reserve, 1):
                        drop = tuple((i, base - n) for i in leaders(scores, width))
                        for i, value in drop:
                            scores[i] = value
                        self.assert_ids(engine.apply(drop), leaders(scores, k))
                    self.assertEqual(held, tuple(range(k)))

    def mixed(self, n, k, seed, repeats):
        rng = Random(seed)
        scores = tuple(rng.randrange(-4, 5) for _ in range(n))
        sizes = (1, 8, 9, 16, 17, 19, 20, 21, 31, 32, 33, n // 4 - 1,
                 n // 4, n // 4 + 1, 0, 1, n, 2, 3, 5)
        batches = []
        for size in sizes * repeats:
            if size > n:
                continue
            batch = tuple((i, rng.randrange(-3, 4) if j % 7 else
                           rng.choice((-1, 1)) * (1 << rng.choice((63, 64, 127))) + i % 4)
                          for j, i in enumerate(rng.sample(range(n), size)))
            batches.append(batch)
        self.replay(scores, k, batches)

    def test_mixed_changes(self):
        for n, k in ((19, 17), (20, 1), (21, 20), (32, 32), (65, 33),
                     (255, 1), (256, 16), (257, 17),
                     (512, 511), (1025, 9), (2048, 91)):
            self.mixed(n, k, 2718, 2)

    def test_large_score_ownership(self):
        def exercise(big):
            for args in MODES:
                with self.assertRaises(TypeError):
                    self.make((big, big, None), 2, *args)
            engines = [self.make((0, big, 1), 2, *args) for args in MODES]
            first = [1] * len(engines)
            for step in range(200):
                i = step % 3
                engine = engines[step % len(engines)]
                self.assertEqual(engine.apply(((i, big + step + 1),))[0], i)
                with self.assertRaises(ValueError):
                    engine.apply(((i, big), (i, big)))
                first[step % len(engines)] = i
                self.assertEqual([item.apply(())[0] for item in engines], first)

        number = 1 << 4096
        before = sys.getrefcount(number)
        exercise(number)
        self.assertEqual(sys.getrefcount(number), before)

    @unittest.skipUnless(STRESS, "set SPEEDUPS_STRESS_FASTTOP=1 for extended checks")
    def test_stress(self):
        for seed in (173, 307):
            for n, k, repeats in ((4095, 127, 8), (8192, 1, 4), (8193, 4097, 3),
                                  (16385, 513, 2), (65537, 33, 1)):
                self.mixed(n, k, seed, repeats)


if __name__ == "__main__":
    unittest.main()
