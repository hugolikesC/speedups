"""Lifetime and partial-selection checks for failure and boundary cases."""
import asyncio
import gc
import unittest
import weakref

if __package__:
    from .execution import run
    from .planning import Node, build_plan
    from .selection import compare, forest
else:
    from execution import run
    from planning import Node, build_plan
    from selection import compare, forest


class Payload:
    pass


class LifetimeTests(unittest.IsolatedAsyncioTestCase):
    async def test_fail_fast_releases_only_unrequested_inputs(self):
        refs = {}

        async def worker(name, inputs):
            if name == "bad":
                raise LookupError(tuple(inputs))
            value = Payload()
            refs[name] = weakref.ref(value)
            return value

        plan = build_plan([Node("drop"), Node("keep"), Node("bad"),
                           Node("join", ("drop", "keep", "bad"))])
        report = await run(plan, worker, policy="fifo", limit=1, fail_fast=True,
                           keep_intermediates=False, targets=("keep", "join", "keep"))
        await asyncio.sleep(0)
        gc.collect()
        # The failing job had no inputs. Its traceback must stay available.
        self.assertEqual(report.errors["bad"].args, ((),))
        self.assertIsNotNone(report.errors["bad"].__traceback__)
        self.assertIsNone(refs["drop"]())
        self.assertIs(refs["keep"](), report.values["keep"])
        self.assertEqual(report.results(["keep", "keep"]), (refs["keep"](),) * 2)

    async def test_propagated_abort_releases_settled_and_unsettled_results(self):
        class Abort(BaseException):
            pass

        async def worker(name, inputs):
            if name == "bad":
                raise Abort()
            value = Payload()
            refs.append(weakref.ref(value))
            return value

        for roots, limit in ((("drop", "bad"), 1), (("bad", "drop"), 2)):
            with self.subTest(roots=roots):
                refs = []
                plan = build_plan([*map(Node, roots), Node("join", roots)])
                try:
                    await run(plan, worker, policy="fifo", limit=limit,
                              keep_intermediates=False)
                except Abort as exc:
                    caught = exc  # Keep the original traceback intact.
                else:
                    self.fail("worker abort did not propagate")
                await asyncio.sleep(0)
                gc.collect()
                self.assertIsNotNone(caught.__traceback__)
                self.assertEqual(len(refs), 1)
                self.assertIsNone(refs[0]())

    async def test_abort_drops_unreported_errors_and_their_inputs(self):
        class Abort(BaseException):
            pass

        refs = []

        async def worker(name, inputs):
            if name == "fail":
                raise RuntimeError()
            if name == "abort":
                raise Abort()
            value = Payload()
            refs.append(weakref.ref(value))
            return value

        plan = build_plan([Node("data"), Node("fail", ("data",)), Node("abort")])
        try:
            await run(plan, worker, policy="serial", keep_intermediates=False)
        except Abort as exc:
            caught = exc
        else:
            self.fail("worker abort did not propagate")
        await asyncio.sleep(0)
        gc.collect()
        self.assertIsNotNone(caught.__traceback__)
        self.assertIsNone(refs[0]())

    async def test_repeated_cancellation_releases_result_returned_during_drain(self):
        started, cleaning, release = asyncio.Event(), asyncio.Event(), asyncio.Event()
        refs = []

        async def worker(name, inputs):
            started.set()
            try:
                await asyncio.Future()
            except asyncio.CancelledError:
                cleaning.set()
                await release.wait()
                value = Payload()
                refs.append(weakref.ref(value))
                return value

        job = asyncio.create_task(run(build_plan([Node("work")]), worker))
        try:
            await asyncio.wait_for(started.wait(), 2)
            job.cancel()
            await asyncio.wait_for(cleaning.wait(), 2)
            job.cancel()
            await asyncio.sleep(0)  # Let the second cancellation reach the drain.
            release.set()
            await job
        except asyncio.CancelledError as exc:
            caught = exc
        else:
            self.fail("parent cancellation did not propagate")
        finally:
            release.set()
            if not job.done():
                job.cancel()
                await asyncio.gather(job, return_exceptions=True)
        await asyncio.sleep(0)
        gc.collect()
        self.assertIsNotNone(caught.__traceback__)
        self.assertIsNone(refs[0]())

    async def test_timeout_drops_discarded_late_result(self):
        refs = []

        async def worker(name, inputs):
            try:
                await asyncio.Future()
            except asyncio.CancelledError:
                value = Payload()
                refs.append(weakref.ref(value))
                return value

        report = await asyncio.wait_for(
            run(build_plan([Node("late")]), worker, timeout=0.001), 2)
        await asyncio.sleep(0)
        gc.collect()
        self.assertIsInstance(report.errors["late"], asyncio.TimeoutError)
        self.assertIsNotNone(report.errors["late"].__traceback__)
        self.assertIsNone(refs[0]())


class SelectionTests(unittest.TestCase):
    def test_valid_subsets_can_preserve_the_maximum(self):
        nodes, roots = forest()
        plan = build_plan(nodes)
        for targets, size in (((), 0), (("input",), 1), ((roots[0],) * 2, 16),
                              ((roots[-1],), 16), (roots, len(nodes))):
            with self.subTest(targets=targets[:2]):
                self.assertEqual(compare(plan, targets, 1)[0], size)


if __name__ == "__main__":
    unittest.main()
