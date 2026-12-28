"""No-training execution of the ordinary stream API."""
import os
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from speedups.accelerator import Accelerator


def fail(value):
    raise AssertionError("unexpected fallback")


def original(job):
    return tuple(tuple(abs(x)*2 for x in items) for items in job)


def stock(i, read):
    return read(str(i))


def batches(width):
    items = (0, 1, 2, 3) * width
    return ((items, None), (items, {"1": 100}), (items, {"1": 2}))


class StreamFirstTests(unittest.TestCase):
    def test_plain_multiple_stages_no_training(self):
        seen = []
        f = lambda x: seen.append(x) or abs(x)
        engine = Accelerator()
        jobs = engine.map(f).then(lambda x: x*2).then(int).streams(baseline=fail)
        values = (2, -8, 12, -4) * 100
        job = (values, (), values[::-1])
        with patch.object(Accelerator, "tune", side_effect=AssertionError):
            for i in (1, 2):
                self.assertEqual(jobs.first(job), original(job))
                self.assertEqual(seen, [2, -8, 12, -4] * i)

    def test_verification_on_whole_job(self):
        jobs = Accelerator(verify=True).map(abs).then(lambda x: x*2).streams(baseline=original)
        job = ((-2, 1, -2, 4) * 100,) * 2
        self.assertEqual(jobs.first(job), original(job))
        bad = Accelerator(verify=True).map(abs).streams(baseline=original)
        with self.assertRaises(AssertionError):
            bad.first(job)

    def test_existing_function_when_probe_or_capacity_says_no(self):
        for options, job in (({}, ()), ({}, ((-3, 4),)), ({}, (tuple(range(500)),)),
                             ({"capacity": 0}, ((4,) * 100,)),
                             ({"strategy": "direct"}, ((4,) * 100,)),
                             ({"capacity": 5}, ((1,) * 64 + tuple(range(6)),))):
            jobs = Accelerator(**options).map(fail).streams(baseline=original)
            self.assertEqual(jobs.first(job), original(job))

    def test_personalized_or_declared_inputs_keep_reference(self):
        engine = Accelerator()
        for jobs in (engine.map(fail, key=str).streams(baseline=original),
                     engine.map(fail).streams(size=5, baseline=original),
                     engine.map(fail).then(int).streams(integers=True, baseline=original)):
            job = ((3, 4) * 100,)
            self.assertEqual(jobs.first(job), original(job))

    def test_custom_key_types_do_not_merge(self):
        show = lambda x: (type(x).__name__, repr(x))
        jobs = Accelerator().map(show).streams()
        for v in (True, 0.0, -0.0, 1+0j, b"1", "1", None, (1,)):
            job = ((1,) * 128, (v,), (1,) * 128)
            self.assertEqual(jobs.first(job), jobs.reference(job))
        self.assertEqual(jobs.first(((),)), ((),))

    def test_bad_inputs_and_failure(self):
        jobs = Accelerator().map(abs).streams()
        for job in ([], ([],), ((1,) * 128, [], (1,) * 128)):
            with self.assertRaises(TypeError):
                jobs.first(job)
        job = ((1, 2, 3) * 100,)
        for error in (ValueError, KeyError, StopIteration):
            def failing(x):
                raise error
            jobs = Accelerator().map(failing).streams()
            with self.assertRaises(RuntimeError if error is StopIteration else error):
                jobs.first(job)

    def test_watched_inputs_are_independent(self):
        program = Accelerator().watch(stock, {"0": 100, "1": 40, "2": 12, "3": 8})
        jobs = program.then(lambda x: x // 2).top(3).streams()
        job = batches(30)
        self.assertEqual(jobs.first(job), jobs.reference(job))
        self.assertEqual(jobs.first(job), jobs.reference(job))
        self.assertEqual(program.fields["1"], 40)


ENABLED = (sys.implementation.name == "cpython" and sys.platform in ("darwin", "linux")
           and sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1")
           and os.environ.get("SPEEDUPS_BUILD_FASTPROGRAM") == "1")


@unittest.skipUnless(ENABLED, "optional native engine")
class NativeStreamFirstTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from speedups.fastprogram import build
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.path = build(tmp.name)

    def test_watched_and_emitted_jobs(self):
        for verify in (False, True):
            engine = Accelerator.from_native(program_path=self.path, verify=verify)
            initial = {"0": 8, "1": 4, "2": 2, "3": 0}
            p = engine.watch(stock, initial).then(lambda x: x//2)
            for method in (p, p.top(2), p.top(2).emit(("a", "b"), style="object")):
                jobs = method.streams(integers=True, size=4)
                job = batches(18)
                self.assertEqual(jobs.first(job), jobs.reference(job))
                self.assertEqual(jobs.first(job), jobs.reference(job))
                self.assertEqual(method.fields, initial)

    def test_choice_and_rejections(self):
        engine = Accelerator.from_native(program_path=self.path)
        p = engine.map(abs).then(lambda x: x*2)
        self.assertEqual(p.streams(integers=True, baseline=fail).first(((3,) * 32,)),
                         ((6,) * 32,))
        bad = p.streams(integers=True, size=4)
        for val, exc in ((4, ValueError), (-1, ValueError), (False, TypeError)):
            with self.assertRaises(exc):
                bad.first(((3,) * 70 + (val,),))
        jobs = engine.watch(stock, {"0": 10}).then(abs).streams(integers=True)
        for frame in (((), []), ([], None), (), 8):
            middle = ((0,) * 70, None)
            with self.assertRaises(TypeError):
                jobs.first((middle, frame, middle))

    def test_bad_baseline_fails_verification(self):
        engine = Accelerator.from_native(program_path=self.path, verify=True)
        jobs = engine.map(abs).then(abs).streams(integers=True, baseline=lambda job: ())
        with self.assertRaises(AssertionError):
            jobs.first(((3,) * 100,))

    def test_empty_watch_remains_two_argument(self):
        engine = Accelerator.from_native(program_path=self.path)
        p = engine.watch(lambda x, read: x+1, {}).then(abs)
        self.assertEqual(p.streams(integers=True).first((((4,) * 100, None),)), ((5,) * 100,))


if __name__ == "__main__":
    unittest.main()
