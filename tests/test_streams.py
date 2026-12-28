"""Fresh stream specifications, whole-job routes and optional native execution."""
import gc
import json
import os
from pathlib import Path
from random import Random
from struct import pack
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import weakref

from speedups.accelerator import Accelerator
from speedups._tune import Tuned


def scripted(winner):
    """Exercise the real tuner and grouping with deterministic synthetic costs."""
    def create(reference, alternatives, samples, **options):
        elapsed = 0

        def wrap(name, fn):
            def invoke(job):
                nonlocal elapsed
                elapsed += 25 if name == winner else 100
                return fn(job)
            return invoke

        return Tuned(wrap("reference", reference),
                     {k: wrap(k, v) for k, v in alternatives.items()},
                     samples, clock=lambda: elapsed, **options)
    return patch("speedups._tune.Tuned", new=create)


def encoded(names, values, style):
    pairs = zip(names, values, strict=True)
    if style == "rows":
        return (json.dumps(sorted(pairs), separators=(",", ":")) + "\n").encode("ascii")
    return json.dumps(dict(pairs), ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def score(item, read):
    return item * read("odd" if (item + read("flip")) % 2 else "even")


class Contract:
    def test_custom_baseline_is_a_real_candidate_and_restored_fallback(self):
        calls = []

        def previous(job):
            calls.append(job)
            return tuple(tuple(i * 2 for i in row) for row in job)

        source = self.engine().map(abs).then(lambda i: i * 2)
        jobs = source.streams(integers=True, size=4, baseline=previous)
        sample = ((2, 3, 0),)
        plain = source.streams().reference(sample)
        self.assertEqual(jobs.reference(sample), plain)
        self.assertEqual(jobs.run("reference", sample), plain)
        self.assertEqual(jobs.reference(()), ())
        self.assertEqual(jobs(sample), plain)
        self.assertEqual(calls, [sample, sample, ()])
        for name in jobs.methods:
            with scripted(name):
                plan = jobs.tune([sample], group=len)
            self.assertEqual(plan.name_for(sample), name)
            calls.clear()
            restored = jobs.restore(plan.profile("double-v1"), revision="double-v1", group=len)
            self.assertFalse(calls)
            self.assertEqual(restored(sample), plain)
            self.assertEqual(len(calls), int(name == "reference"))
            self.assertEqual(restored(((), sample[0])), ((), plain[0]))
            self.assertEqual(calls[-1], ((), sample[0]))

    def test_custom_baseline_checks(self):
        source = self.engine(verify=True).map(abs)
        with self.assertRaises(TypeError):
            source.streams(baseline=42)
        with scripted("reference"), self.assertRaises(AssertionError):
            source.streams(baseline=lambda job: ((True,),)).tune([((1,),)])
        jobs = source.streams(baseline=lambda job: job)
        with scripted("configured"):
            selected = jobs.tune([((1,),)])
        with self.assertRaises(AssertionError):
            selected(((-1,),))
        with self.assertRaises(TypeError):
            jobs.reference([()])
        def failed(job):
            raise LookupError("original failure")
        with self.assertRaisesRegex(LookupError, "original failure"):
            source.streams(baseline=failed).reference(())

    def test_map_domain_repeats_and_more_ranks_than_ids(self):
        names = tuple("pos" + str(i) for i in range(8))
        for size in (3, 256):
            items = (size - 1, 1, 0, 1, 0, 1, 1, 0, 0) * 2
            job = (items, items[::-1], items)
            source = self.engine(strategy="reuse", verify=True).map(lambda i: 3*i).then(abs)
            jobs = source.top(8).emit(names, style="object").streams(integers=True, size=size)
            expected = tuple(encoded(names, sorted(range(len(row)),
                                                   key=lambda j: (-row[j], j))[:8], "object")
                             for row in job)
            for method in jobs.methods:
                self.assertEqual(jobs.run(method, job), expected)

    def test_branch_updates_pressure_ranking_and_json(self):
        rng = Random(720314)
        initial = {"flip": 0, "odd": 7, "even": -4}
        names = ("三", "q\"", "2", "")
        for strategy, cap in (("auto", 0), ("auto", 6), ("reuse", 35), ("direct", 16)):
            engine = self.engine(strategy=strategy, capacity=cap, verify=bool(cap % 2))
            program = engine.watch(score, initial).then(abs).top(4)
            program((1, 2, 3, 4), {"odd": 9})
            for style in (None, "rows", "object"):
                source = program if style is None else program.emit(names, style=style)
                jobs = source.streams(integers=True, size=13)
                saved = []
                for _ in range(5):
                    state = dict(initial, odd=9)
                    frames, expected = [], []
                    for i in range(12):
                        items = tuple(rng.randrange(13) for _ in range(rng.choice((4, 8, 80))))
                        if i % 3:
                            items = frames[-1][0]
                        updates = (None if i % 4 == 0 else
                                   {"flip": i % 2, "odd": rng.choice((1, 9, 1 << 150)), "even": -i})
                        frames.append((items, updates))
                        state.update(updates or {})
                        scores = [abs(score(item, state.__getitem__)) for item in items]
                        ids = tuple(sorted(range(len(items)), key=lambda j: (-scores[j], j))[:4])
                        expected.append(ids if style is None else encoded(names, ids, style))
                    for name in jobs.methods:
                        actual = jobs.run(name, tuple(frames))
                        self.assertEqual(actual, tuple(expected))
                        saved.append((actual, tuple(expected)))
                for answer, old in saved:
                    self.assertEqual(answer, old)
                self.assertEqual(source.fields, dict(initial, odd=9))

    def test_emission_failures_and_atomicity(self):
        for style in ("rows", "object"):
            names = ("z", "雪")
            for verify in (False, True):
                source = (self.engine(verify=verify).watch(lambda x, r: x + r("n"), {"n": 4})
                          .then(abs).emit(names, style=style))
                source((0, 1), {"n": 7})
                jobs = source.streams(integers=True, size=2)
                source((0, 1), {"n": 12})
                prior = source.stats
                first = ((1, 0), None)
                good = ((1, 0), {"n": 91})
                for name in jobs.methods:
                    saved = jobs.run(name, (first, good))
                    for frame in (((1,), {"n": 111}), ((1, 0), {"n": 1 << 350})):
                        with self.assertRaises(ValueError):
                            jobs.run(name, (good, frame))
                        self.assertEqual(jobs.run(name, (first,)), (encoded(names, (8, 7), style),))
                    self.assertEqual(saved[1], encoded(names, (92, 91), style))
                self.assertEqual(source.fields, {"n": 12})
                self.assertEqual(source.stats, prior)

    def test_opt_in_ids_and_fields_are_checked_on_all_paths(self):
        class Int(int):
            pass

        class Str(str):
            pass

        class Mimic:
            def __hash__(self):
                return hash(1)

            def __eq__(self, _):
                return True

        program = self.engine().watch(lambda i, r: r("n"), {"n": 4}).then(abs)
        for integers, size in ((True, 3), (True, None), (False, 3)):
            jobs = program.streams(integers=integers, size=size)
            for method in jobs.methods:
                good = ((1, 1), None)
                for bad in (Int(1), 1.0, True, False, Mimic(), b"1"):
                    with self.assertRaises(TypeError):
                        jobs.run(method, (good, ((bad, 1), None)))
                if size:
                    for bad in (-1, 3, 2**500):
                        with self.assertRaises(ValueError):
                            jobs.run(method, (good, ((1, bad), None)))
                if integers:
                    for updates, error in (({"added": 4}, KeyError), ({"": 2}, ValueError),
                                           ({Str("n"): 9}, TypeError), ({"n": False}, TypeError),
                                           ({"n": Int(1)}, TypeError), ({"n": 4.0}, TypeError)):
                        with self.assertRaises(error):
                            jobs.run(method, (good, ((), updates)))
                self.assertEqual(jobs.run(method, (good,)), ((4, 4),))

    def test_late_failure_and_new_call(self):
        def watch(i, read):
            value = read("n")
            if value == 80:
                raise ArithmeticError
            if value == 90:
                raise StopIteration
            return i + value

        program = self.engine().watch(watch, {"n": 4}).then(abs)
        jobs = program.streams(integers=True, size=2)
        for method in jobs.methods:
            for n, error in ((80, ArithmeticError), (90, RuntimeError)):
                with self.assertRaises(error):
                    jobs.run(method, (((0,), {"n": 12}), ((1,), {"n": n})))
                self.assertEqual(jobs.run(method, (((1,), None),)), ((5,),))
        self.assertEqual(program.fields, {"n": 4})


class Portable(Contract, unittest.TestCase):
    engine = Accelerator

    def test_logging_demonstrates_scope_no_domain_inference(self):
        calls = []

        def first(i):
            calls.append(i)
            return i

        source = Accelerator(strategy="reuse").map(first).then(abs)
        job = ((1, 1), (1, 1))
        basic = source.streams()
        self.assertEqual(basic.methods, ("reference", "configured"))
        self.assertEqual(basic.reference(job), job)
        self.assertEqual(calls, [1, 1, 1, 1])
        calls.clear()
        self.assertEqual(basic(job), job)
        self.assertEqual(basic(job), job)
        self.assertEqual(calls, [1, 1])
        with self.assertRaises(ValueError):
            basic.run("table", job)
        with self.assertRaises(TypeError):
            basic.run(b"reference", job)
        calls.clear()
        jobs = source.streams(size=5, integers=True)
        self.assertEqual(jobs.methods, ("reference", "configured", "integers", "table"))
        self.assertEqual(jobs.run("table", ()), ())
        self.assertEqual(calls, [])
        self.assertEqual(jobs.run("table", ((),)), ((),))
        self.assertEqual(calls, list(range(5)))
        self.assertEqual(source.stats.inputs, 0)

    def test_capture_and_release_projected_items(self):
        class Row:
            def __init__(self, x):
                self.x = x

        value = Row(2)
        source = (Accelerator(verify=True).map(lambda r: (r.x, r.x + 1), key=lambda r: r.x)
                  .then(lambda p: p[1], key=lambda p: p[1]).then(abs))
        jobs, parent, item = source.streams(), weakref.ref(source), weakref.ref(value)
        job = ((value, value, Row(7)),)
        with scripted("configured"):
            plan = jobs.tune([job])
        self.assertEqual(plan(job), ((3, 3, 8),))
        del source, value, job
        gc.collect()
        self.assertIsNone(parent())
        self.assertIsNone(item())

    def test_table_opt_in_requires_totality_beyond_observed_items(self):
        jobs = Accelerator().map(lambda i: 10 // i).streams(size=3)
        job = ((1, 2),)
        self.assertEqual(jobs.reference(job), ((10, 5),))
        self.assertEqual(jobs(job), ((10, 5),))
        with self.assertRaises(ZeroDivisionError):
            jobs.run("table", job)
        with scripted("configured"), self.assertRaises(ZeroDivisionError):
            jobs.tune((job,))
        self.assertEqual(jobs(job), ((10, 5),))

    def test_watch_empty_commits_and_bit_distinct_keys(self):
        def get(name, read):
            try:
                return read(name)
            except KeyError:
                return "missing"

        program = Accelerator(verify=True).watch(get, {})
        before = program.streams()
        program((), {"n": -0.0})
        jobs = program.streams()
        program.reset()
        one = (("n",), None)
        self.assertEqual(before((one,)), (("missing",),))
        job = (one, ((), {"n": 0.0}), one, (("n",), {"n": False}), (("n",), {"n": 0}))
        for m in jobs.methods:
            out = jobs.run(m, job)
            self.assertEqual(pack(">dd", out[0][0], out[2][0]), pack(">dd", -0.0, 0.0))
            self.assertIs(out[3][0], False)
            self.assertIs(type(out[4][0]), int)
        self.assertEqual(program.fields, {})

    def test_shape_settings_and_reentry(self):
        class Tuple(tuple):
            pass

        class Dict(dict):
            pass

        engine = Accelerator()
        empty = engine.map(abs)
        for bad in (empty, empty.then(abs).then(abs), engine.map(abs, key=abs).then(abs),
                    empty.then(int, key=int)):
            with self.assertRaises(ValueError):
                bad.streams(integers=True)
        for state, error in (({"": 0}, ValueError), ({"x": False}, TypeError)):
            with self.assertRaises(error):
                engine.watch(score, state).then(abs).streams(integers=True)
        for size in (True, 1.0, "3"):
            with self.assertRaises(TypeError):
                empty.streams(size=size)
        for size in (0, -1, sys.maxsize + 1):
            with self.assertRaises(ValueError):
                empty.streams(size=size)
        with self.assertRaises(TypeError):
            empty.streams(integers=1)
        watched = engine.watch(lambda x, read: x, {}).then(abs).streams(integers=True, size=4)
        for name in watched.methods:
            for job in ([], Tuple(), ([(1,), None],), (Tuple(((1,), None)),), ((),),
                        (([], None),), ((Tuple(), {}),), (((), []),), (((), Dict()),)):
                with self.assertRaises(TypeError):
                    watched.run(name, job)
        ranked = empty.top(2).streams()
        for name in ranked.methods:
            with self.assertRaises(ValueError):
                ranked.run(name, ((1,),))
        op = engine.map(lambda item: op.streams())
        with self.assertRaises(RuntimeError):
            op((1,))

    def test_writers_are_fresh_and_parent_free(self):
        from speedups._output import Output

        seen = []

        def build(*args):
            output = Output(*args)
            seen.append(output.writer)
            return output

        program = Accelerator().map(abs).then(int).emit(("n",))
        jobs = program.streams(integers=True, size=2)
        job = ((1,), (1,))
        with patch("speedups._output.Output", new=build):
            for name in jobs.methods:
                for _ in range(2):
                    self.assertEqual(jobs.run(name, job), (b'[["n",1]]\n',)*2)
        self.assertEqual(len({id(w) for w in seen}), 8)
        self.assertNotIn(program._output.writer, seen)

    def test_guard_profile_and_dispatch(self):
        source = Accelerator(verify=True).map(abs).then(int).top(2)
        jobs = source.streams(integers=True, size=5)
        samples = (((1, 4, 4),), ((3, 2), (4, 0)))
        for winner in jobs.methods:
            with scripted(winner):
                plan = jobs.tune(iter(samples), group=len, rounds=4, max_loss=0)
            self.assertEqual([r.name for r in plan.timings], list(jobs.methods)*2)
            self.assertEqual(plan.name_for(samples[0]), winner)
            profile = plan.profile("v1")
            restored = jobs.restore(profile, revision="v1", group=len)
            self.assertEqual(plan.decisions, restored.decisions)
            self.assertEqual(restored.timings, ())
            self.assertEqual(restored(samples[0]), ((1, 2),))
            self.assertEqual(restored.name_for(()), "reference")
            self.assertEqual(restored(()), ())
            with self.assertRaises(ValueError):
                jobs.restore(profile, revision="v2", group=len)
            with self.assertRaises(ValueError):
                jobs.restore(profile, revision="v1")
            if winner in {"integers", "table"}:
                with self.assertRaises(ValueError):
                    source.streams().restore(profile, revision="v1", group=len)
        with scripted("configured"):
            self.assertEqual(jobs.tune(samples, min_gain=76).name_for(samples[0]), "reference")

    def test_bad_projections_and_invalid_integer_callbacks(self):
        p = Accelerator(strategy="reuse").map(abs, key=lambda x: 0)
        with scripted("configured"), self.assertRaises(AssertionError):
            p.streams().tune([((1, 2),)])
        with self.assertRaises(AssertionError):
            Accelerator(verify=True, strategy="reuse").map(abs, key=lambda i: 0).streams()(((1, 2),))
        for score_fn, post in ((lambda i: True, abs), (int, lambda i: 1.0)):
            plan = Accelerator().map(score_fn).then(post).streams(integers=True)
            with self.assertRaises(TypeError):
                plan.run("integers", ((1,),))


@unittest.skipUnless(sys.implementation.name == "cpython" and sys.platform in ("darwin", "linux")
                     and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1")
                     and all(os.environ.get("SPEEDUPS_BUILD_FAST" + part) == "1"
                             for part in ("PROGRAM", "ROWS", "OBJECTS", "TOP")), "optional native")
class Native(Contract, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from speedups import fastobjects, fastprogram, fastrows, fasttop
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        root = Path(directory.name)
        cls.paths = dict(program_path=fastprogram.build(root/"program"),
                         row_path=fastrows.build(root/"rows"),
                         object_path=fastobjects.build(root/"objects"),
                         top_path=fasttop.build(root/"top"))

    def engine(self, **settings):
        return Accelerator.from_native(**self.paths, **settings)


if __name__ == "__main__":
    unittest.main()
