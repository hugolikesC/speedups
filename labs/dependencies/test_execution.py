"""Adversarial scheduler tests with an in-process, event-controlled worker."""

import asyncio
import gc
import unittest
import weakref
from collections import Counter

if __package__:
    from .execution import run
    from .planning import Node, build_plan
else:
    from execution import run
    from planning import Node, build_plan


class Probe:
    """Trace actual overlap, payloads and cancellation through async cleanup."""

    def __init__(self, *, hold=(), errors=None, outputs=None):
        self.gates = {key: asyncio.Event() for key in hold}
        self.errors = errors or {}
        self.outputs = outputs or {}
        self.started = []
        self.finished = []
        self.cancelled = []
        self.active = 0
        self.peak = 0
        self.entered = {}
        self.exited = {}
        self.inputs = {}
        self.prior = {}

    def start(self, key):
        return self.entered.setdefault(key, asyncio.Event())

    def end(self, key):
        return self.exited.setdefault(key, asyncio.Event())

    async def call(self, key, inputs):
        self.started.append(key)
        self.inputs[key] = dict(inputs)
        self.prior[key] = set(self.finished)
        self.active += 1
        self.peak = max(self.peak, self.active)
        self.start(key).set()
        try:
            if key in self.gates:
                await self.gates[key].wait()
            if key in self.errors:
                raise self.errors[key]
            return self.outputs.get(key, key)
        except asyncio.CancelledError:
            self.cancelled.append(key)
            raise
        finally:
            # Force cleanup to suspend, even when the call is cancelled.
            await asyncio.sleep(0)
            self.active -= 1
            self.finished.append(key)
            self.end(key).set()


class ExecutionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.existing = asyncio.all_tasks()

    async def asyncTearDown(self):
        await asyncio.sleep(0)
        pending = asyncio.all_tasks() - self.existing - {asyncio.current_task()}
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.wait(pending, timeout=1)
            self.fail(f"executor left {len(pending)} live task(s)")

    async def checkpoint(self, *events):
        """Only a watchdog. The test controls progress with events."""
        await asyncio.wait_for(asyncio.gather(*(e.wait() for e in events)), 2)

    def check_cleanup(self, probe):
        self.assertEqual(probe.active, 0)
        self.assertEqual(Counter(probe.started), Counter(probe.finished))

    async def test_empty_and_invalid_settings(self):
        probe = Probe()
        report = await run(build_plan([]), probe.call)
        self.assertTrue(report.ok)
        self.assertEqual(report.peak, 0)
        self.assertEqual(report.order, ())
        self.assertEqual(dict(report.values), {})
        self.assertEqual(dict(report.states), {})
        plan = build_plan([Node("root")])
        bad = [{"limit": x} for x in (False, True, 0, -1, 1.5)]
        bad += [{"timeout": x} for x in (0, -1, True, float("inf"), float("nan"), 10**400)]
        bad += [{"policy": "unknown"}, {"targets": ["absent"]}, {"targets": "root"},
                {"fail_fast": 1}, {"cancel_unused": 0}, {"keep_intermediates": 1}]
        for options in bad:
            with self.subTest(options=options), self.assertRaises(ValueError):
                await run(plan, probe.call, **options)
        self.assertEqual(probe.started, [])

    async def test_diamond_joins_exact_inputs_after_both_parents(self):
        # Declaration order and completion order both differ from dependency order.
        plan = build_plan([
            Node("join", ("right", "left")),
            Node("left", ("root",)),
            Node("root"),
            Node("right", ("root",)),
        ])
        probe = Probe(hold=("left", "right"),
                      outputs={"root": None, "right": 0, "left": False})
        mutable = []

        async def call(name, inputs):
            try:
                inputs["unexpected"] = None
            except TypeError:
                pass
            else:
                mutable.append(name)
            return await probe.call(name, inputs)

        job = asyncio.create_task(run(plan, call, limit=2))
        await self.checkpoint(probe.start("left"), probe.start("right"))
        self.assertEqual(probe.active, 2)
        probe.gates["left"].set()
        await self.checkpoint(probe.end("left"))
        self.assertNotIn("join", probe.started)
        probe.gates["right"].set()
        report = await asyncio.wait_for(job, 2)
        self.assertTrue(report.ok)
        self.assertEqual(mutable, [])
        self.assertEqual(probe.inputs["root"], {})
        self.assertEqual(probe.inputs["left"], {"root": None})
        self.assertEqual(probe.inputs["right"], {"root": None})
        self.assertEqual(set(probe.inputs["join"]), {"left", "right"})
        self.assertIs(probe.inputs["join"]["left"], False)
        self.assertIs(type(probe.inputs["join"]["right"]), int)
        self.assertEqual(probe.inputs["join"]["right"], 0)
        self.assertEqual(probe.prior["join"], {"root", "left", "right"})
        self.assertEqual(report.order, ("root", "left", "right", "join"))
        self.assertEqual(report.peak, 2)
        self.assertGreaterEqual(report.elapsed, 0)
        self.check_cleanup(probe)

    async def test_ready_priorities_are_reconsidered_after_every_completion(self):
        plan = build_plan([
            Node("flat", duration=4),
            Node("root", duration=1),
            Node("long", ("root",), duration=5),
            Node("tie", duration=4),
            Node("short", ("root",), duration=2),
        ])
        # root has score 6. Its newly available child has score 5.
        expected = {
            "critical": ("root", "long", "flat", "tie", "short"),
            "levels": ("root", "flat", "tie", "long", "short"),
        }
        for policy, order in expected.items():
            with self.subTest(policy=policy):
                probe = Probe()
                report = await run(plan, probe.call, limit=1, policy=policy)
                self.assertTrue(report.ok)
                self.assertEqual(report.order, order)
                self.assertEqual(tuple(probe.started), order)
                self.check_cleanup(probe)
        fifo = await run(plan, Probe().call, limit=1, policy="fifo")
        self.assertEqual(fifo.order[:3], ("flat", "root", "tie"))

    async def test_depth_prefers_latest_parent_then_declared_sibling_order(self):
        plan = build_plan([
            Node("a"), Node("b"), Node("pending"),
            Node("a1", ("a",)), Node("b1", ("b",)),
            Node("a2", ("a",)), Node("b2", ("b",)), Node("tail", ("b1",)),
        ])
        probe = Probe(hold=("a", "b"))
        job = asyncio.create_task(run(plan, probe.call, limit=2, policy="depth"))
        await self.checkpoint(probe.start("a"), probe.start("b"))
        # Both finish in one batch, with b completing last.
        probe.gates["a"].set()
        probe.gates["b"].set()
        report = await asyncio.wait_for(job, 2)
        self.assertTrue(report.ok)
        self.assertEqual(probe.finished[:2], ["a", "b"])
        self.assertEqual(report.order, ("a", "b", "b1", "b2", "tail", "a1", "a2", "pending"))
        self.check_cleanup(probe)

    async def test_staggered_depth_bounds_outstanding_producer_digest_pairs(self):
        slots, count = 3, 8
        sources = tuple(f"s{i}" for i in range(count))
        digests = tuple(f"d{i}" for i in range(count))
        plan = build_plan([
            *(Node(s) for s in sources),
            *(Node(d, (s,)) for d, s in zip(digests, sources)),
            Node("join", digests),
        ])
        for policy, expected in (("depth", slots), ("fifo", count)):
            with self.subTest(policy=policy):
                # Pin two producers until the third slot processes all other pairs.
                release = asyncio.Event()
                outstanding = peak = finished = 0

                async def worker(key, inputs):
                    nonlocal outstanding, peak, finished
                    if key == "join":
                        return tuple(inputs[d] for d in digests)
                    if not inputs:
                        outstanding += 1
                        peak = max(peak, outstanding)
                        if key in sources[:slots-1]:
                            await release.wait()
                        return key
                    outstanding -= 1
                    finished += 1
                    if finished == count - slots + 1:
                        release.set()
                    return next(iter(inputs.values()))

                report = await asyncio.wait_for(run(
                    plan, worker, limit=slots, policy=policy, keep_intermediates=False), 2)
                self.assertEqual(report.results(), (sources,))
                self.assertEqual((outstanding, peak), (0, expected))

    async def test_new_ready_work_overlaps_a_stalled_sibling(self):
        plan = build_plan([
            Node("slow"), Node("quick"), Node("next", ("quick",)),
        ])
        for policy in ("critical", "fifo"):
            with self.subTest(policy=policy):
                probe = Probe(hold=("slow", "quick", "next"))
                job = asyncio.create_task(run(plan, probe.call, limit=2, policy=policy))
                await self.checkpoint(probe.start("slow"), probe.start("quick"))
                probe.gates["quick"].set()
                await self.checkpoint(probe.start("next"))
                self.assertEqual(probe.active, 2)
                self.assertEqual(probe.prior["next"], {"quick"})
                probe.gates["next"].set()
                probe.gates["slow"].set()
                report = await asyncio.wait_for(job, 2)
                self.assertTrue(report.ok)
                self.check_cleanup(probe)

    async def test_levels_refill_within_layer_then_wait_at_barrier(self):
        plan = build_plan([
            Node("slow", duration=8), Node("quick", duration=1),
            Node("next", ("quick",), duration=6), Node("spare", duration=1),
        ])
        probe = Probe(hold=("slow", "quick", "spare"))
        job = asyncio.create_task(run(plan, probe.call, limit=2, policy="levels"))
        await self.checkpoint(probe.start("slow"), probe.start("quick"))
        probe.gates["quick"].set()
        await self.checkpoint(probe.start("spare"))
        self.assertNotIn("next", probe.started)
        probe.gates["spare"].set()
        await self.checkpoint(probe.end("spare"))
        probe.gates["slow"].set()
        report = await asyncio.wait_for(job, 2)
        self.assertTrue(report.ok)
        self.assertEqual(probe.prior["next"], {"quick", "slow", "spare"})
        self.check_cleanup(probe)

    async def test_selected_outputs_share_ancestors_and_ignore_other_failures(self):
        plan = build_plan([
            Node("other"), Node("root"), Node("a", ("root",)),
            Node("b", ("root",)), Node("unused", ("a",)),
        ])
        probe = Probe(errors={"unused": RuntimeError(), "other": RuntimeError()})
        report = await run(plan, probe.call, targets=iter(("b", "a")))
        self.assertTrue(report.ok)
        self.assertCountEqual(probe.started, ["root", "a", "b"])
        self.assertEqual(set(report.states), {"root", "a", "b"})
        self.assertEqual(set(report.values), {"root", "a", "b"})
        self.assertEqual(dict(report.errors), {})
        self.check_cleanup(probe)

    async def test_failure_or_child_cancel_blocks_only_descendants(self):
        plan = build_plan([
            Node("bad"), Node("good"), Node("child", ("bad",)),
            Node("later", ("good",)), Node("join", ("child", "later")),
            Node("end", ("join",)),
        ])
        for policy in ("serial", "levels", "fifo", "critical"):
            for cause in (RuntimeError("injected"), asyncio.CancelledError()):
                with self.subTest(policy=policy, cause=type(cause)):
                    probe = Probe(errors={"bad": cause})
                    report = await asyncio.wait_for(
                        run(plan, probe.call, limit=2, policy=policy), 2)
                    self.assertFalse(report.ok)
                    cancelled = isinstance(cause, asyncio.CancelledError)
                    state = "cancelled" if cancelled else "failed"
                    self.assertEqual(dict(report.states), {
                        "bad": state, "good": "succeeded", "child": "blocked",
                        "later": "succeeded", "join": "blocked", "end": "blocked",
                    })
                    self.assertEqual(dict(report.values), {"good": "good", "later": "later"})
                    self.assertEqual(set(report.errors), set() if cancelled else {"bad"})
                    if not cancelled:
                        self.assertIsInstance(report.errors["bad"], RuntimeError)
                    self.assertCountEqual(probe.started, ["bad", "good", "later"])
                    self.check_cleanup(probe)

    async def test_fail_fast_drains_active_sibling_and_never_launches_backlog(self):
        plan = build_plan([Node(k) for k in ("bad", "live", "queued")])
        for cause in (RuntimeError("injected"), asyncio.CancelledError()):
            with self.subTest(cause=type(cause)):
                probe = Probe(hold=("bad", "live"), errors={"bad": cause})
                job = asyncio.create_task(run(
                    plan, probe.call, policy="fifo", limit=2, fail_fast=True))
                await self.checkpoint(probe.start("bad"), probe.start("live"))
                probe.gates["bad"].set()
                report = await asyncio.wait_for(job, 2)
                self.assertFalse(report.ok)
                self.assertEqual(report.order, ("bad", "live"))
                self.assertIn("live", probe.cancelled)
                self.assertEqual(report.states["live"], "cancelled")
                self.assertEqual(report.states["queued"], "cancelled")
                self.assertNotIn("queued", probe.started)
                self.check_cleanup(probe)

    async def test_external_cancellation_propagates_after_async_cleanup(self):
        plan = build_plan([Node(k) for k in ("a", "b", "queued")])
        for timeout in (None, 5.0):
            with self.subTest(timeout=timeout):
                probe = Probe(hold=("a", "b", "queued"))
                job = asyncio.create_task(run(plan, probe.call, limit=2, timeout=timeout))
                await self.checkpoint(probe.start("a"), probe.start("b"))
                job.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await asyncio.wait_for(job, 2)
                self.assertCountEqual(probe.cancelled, ["a", "b"])
                self.assertNotIn("queued", probe.started)
                self.check_cleanup(probe)

    async def test_timeout_is_per_job_and_does_not_exhaust_queued_budget(self):
        plan = build_plan([
            Node("stalled"), Node("after", ("stalled",)), Node("independent"),
        ])
        probe = Probe(hold=("stalled",))
        report = await asyncio.wait_for(
            run(plan, probe.call, limit=1, timeout=0.05, policy="fifo"), 2)
        self.assertFalse(report.ok)
        self.assertEqual(set(report.errors), {"stalled"})
        self.assertIsInstance(report.errors["stalled"], asyncio.TimeoutError)
        self.assertEqual(dict(report.states), {
            "stalled": "failed", "after": "blocked", "independent": "succeeded",
        })
        self.assertEqual(probe.cancelled, ["stalled"])
        self.assertEqual(probe.started, ["stalled", "independent"])
        self.check_cleanup(probe)

    async def test_wide_fanout_hits_but_never_exceeds_limit(self):
        leaves = tuple(f"leaf-{i}" for i in range(17))
        plan = build_plan([
            Node("join", leaves),
            *[Node(k, ("root",)) for k in leaves],
            Node("root"),
        ])
        for policy in ("serial", "levels", "fifo", "critical"):
            with self.subTest(policy=policy):
                cap = 1 if policy == "serial" else 3
                probe = Probe(hold=leaves)
                existing = asyncio.all_tasks()
                job = asyncio.create_task(run(plan, probe.call, limit=3, policy=policy))
                await self.checkpoint(*(probe.start(k) for k in leaves[:cap]))
                self.assertEqual(probe.active, cap)
                # A semaphore around one task per job would still hit the
                # worker cap but allocate a task for every waiting leaf.
                allocated = asyncio.all_tasks() - existing - {job}
                self.assertLessEqual(len(allocated), cap)
                for gate in probe.gates.values():
                    gate.set()
                report = await asyncio.wait_for(job, 2)
                self.assertTrue(report.ok)
                self.assertEqual(probe.peak, cap)
                self.assertEqual(report.peak, cap)
                self.assertCountEqual(probe.started, ["root", *leaves, "join"])
                self.assertEqual(probe.inputs["join"], {k: k for k in leaves})
                self.check_cleanup(probe)

    async def test_prune_orphaned_running_and_unstarted_prerequisites(self):
        plan = build_plan([
            Node("bad"), Node("live"), Node("queued"),
            Node("branch", ("live", "queued")), Node("join", ("bad", "branch")),
        ])
        probe = Probe(hold=("bad", "live"), errors={"bad": ValueError()})
        job = asyncio.create_task(run(
            plan, probe.call, policy="fifo", limit=2,
            targets=("join",), cancel_unused=True))
        await self.checkpoint(probe.start("bad"), probe.start("live"))
        probe.gates["bad"].set()
        report = await asyncio.wait_for(job, 2)
        self.assertFalse(report.ok)
        self.assertEqual(report.order, ("bad", "live"))
        self.assertEqual(probe.cancelled, ["live"])
        self.assertEqual(dict(report.states), {
            "bad": "failed", "live": "cancelled", "queued": "cancelled",
            "branch": "cancelled", "join": "blocked",
        })
        self.assertEqual(set(report.errors), {"bad"})
        self.check_cleanup(probe)

    async def test_pruning_retains_a_shared_prerequisite_until_its_last_consumer(self):
        plan = build_plan([
            Node("bad"), Node("shared"), Node("second"),
            Node("branch", ("shared",)), Node("join", ("bad", "branch")),
            Node("other", ("shared", "second")),
        ])
        for fail_second in (False, True):
            with self.subTest(fail_second=fail_second):
                errors = {"bad": ValueError()}
                if fail_second:
                    errors["second"] = RuntimeError()
                probe = Probe(hold=("bad", "shared", "second"), errors=errors)
                job = asyncio.create_task(run(
                    plan, probe.call, limit=2, policy="fifo",
                    targets=iter(("join", "other")), cancel_unused=True))
                await self.checkpoint(probe.start("bad"), probe.start("shared"))
                probe.gates["bad"].set()
                # A vacant slot for second proves the first failure was processed.
                await self.checkpoint(probe.start("second"))
                self.assertFalse(probe.end("shared").is_set())
                probe.gates["second"].set()
                if not fail_second:
                    probe.gates["shared"].set()
                report = await asyncio.wait_for(job, 2)
                self.assertFalse(report.ok)
                self.assertEqual(report.states["branch"], "cancelled")
                self.assertEqual(report.states["join"], "blocked")
                self.assertNotIn("branch", probe.started)
                if fail_second:
                    self.assertEqual(report.states["other"], "blocked")
                    self.assertEqual(report.states["shared"], "cancelled")
                    self.assertEqual(probe.cancelled, ["shared"])
                else:
                    self.assertEqual(report.states["other"], "succeeded")
                    self.assertEqual(report.states["shared"], "succeeded")
                    self.assertEqual(probe.cancelled, [])
                self.check_cleanup(probe)

    async def test_no_pruning_by_default_or_when_every_node_is_requested(self):
        plan = build_plan([
            Node("bad"), Node("live"), Node("queued"),
            Node("join", ("bad", "live", "queued")),
        ])
        for options in ({"targets": ("join",)}, {"cancel_unused": True}):
            with self.subTest(options=options):
                probe = Probe(hold=("bad", "live"), errors={"bad": ValueError()})
                job = asyncio.create_task(run(
                    plan, probe.call, policy="fifo", limit=2, **options))
                await self.checkpoint(probe.start("bad"), probe.start("live"))
                probe.gates["bad"].set()
                await self.checkpoint(probe.start("queued"))
                probe.gates["live"].set()
                report = await asyncio.wait_for(job, 2)
                self.assertEqual(report.states["join"], "blocked")
                self.assertEqual(report.states["live"], "succeeded")
                self.assertEqual(report.states["queued"], "succeeded")
                self.assertEqual(probe.cancelled, [])
                self.check_cleanup(probe)

    async def test_results_follow_declaration_or_explicit_order_including_duplicates(self):
        plan = build_plan([
            Node("sink", ("a", "b")), Node("omitted"), Node("b"), Node("a"),
        ])
        probe = Probe(hold=("a", "b"), outputs={"sink": 9, "a": 3, "b": 6})
        job = asyncio.create_task(run(plan, probe.call, targets=["sink"]))
        await self.checkpoint(probe.start("a"), probe.start("b"))
        probe.gates["a"].set()
        await self.checkpoint(probe.end("a"))
        probe.gates["b"].set()
        report = await asyncio.wait_for(job, 2)
        self.assertEqual(probe.finished, ["a", "b", "sink"])
        self.assertEqual(report.order, ("b", "a", "sink"))
        self.assertEqual(tuple(report.values), ("sink", "b", "a"))
        self.assertEqual(tuple(report.states), ("sink", "b", "a"))
        self.assertEqual(report.results(), (9, 6, 3))
        self.assertEqual(report.results(iter(("a", "sink", "a", "b"))), (3, 9, 3, 6))
        self.assertEqual(report.results([]), ())
        with self.assertRaises(KeyError):
            report.results(("omitted",))
        with self.assertRaises(TypeError):
            report.results("a")
        for mapping in report.values, report.states, report.spans, report.errors:
            with self.assertRaises(TypeError):
                mapping["a"] = None
        self.assertEqual(set(report.spans), {"a", "b", "sink"})
        for begin, end in report.spans.values():
            self.assertLessEqual(0, begin)
            self.assertLessEqual(begin, end)
            self.assertLessEqual(end, report.elapsed)
        for parent in ("a", "b"):
            self.assertLessEqual(report.spans[parent][1], report.spans["sink"][0])
        self.check_cleanup(probe)

    async def test_results_raise_on_first_requested_unsuccessful_job(self):
        plan = build_plan([
            Node("blocked", ("fail",)), Node("good"), Node("fail"),
        ])
        report = await run(plan, Probe(errors={"fail": RuntimeError()}).call)
        self.assertEqual(tuple(report.states), ("blocked", "good", "fail"))
        self.assertEqual(tuple(report.values), ("good",))
        self.assertEqual(report.results(["good"]), ("good",))
        with self.assertRaises(KeyError) as missing:
            report.results()
        self.assertEqual(missing.exception.args, ("blocked",))
        with self.assertRaises(KeyError) as failed:
            report.results(["good", "fail", "absent"])
        self.assertEqual(failed.exception.args, ("fail",))

    async def test_fail_fast_observes_failure_before_refilling_a_free_slot(self):
        plan = build_plan([Node("first"), Node("failure"), Node("pending")])
        for policy in ("critical", "fifo", "levels"):
            for cancel in (False, True):
                with self.subTest(policy=policy, cancel=cancel):
                    started = []

                    async def worker(key, inputs):
                        started.append(key)
                        if key == "failure":
                            # The first completion wakes the scheduler just before
                            # this task's done callback is dispatched.
                            await asyncio.sleep(0)
                            if cancel:
                                asyncio.current_task().cancel()
                                return
                            raise RuntimeError("failed before refill")

                    report = await run(plan, worker, limit=2, policy=policy, fail_fast=True)
                    self.assertEqual(started, ["first", "failure"])
                    self.assertEqual(report.order, ("first", "failure"))
                    self.assertEqual(report.states["failure"], "cancelled" if cancel else "failed")
                    self.assertEqual(report.states["pending"], "cancelled")

    async def test_prune_lost_consumer_before_a_late_done_callback(self):
        plan = build_plan([
            Node("first"), Node("bad"), Node("pending"), Node("join", ("pending", "bad")),
        ])
        started = []

        async def worker(key, inputs):
            started.append(key)
            if key == "bad":
                await asyncio.sleep(0)
                raise RuntimeError("join no longer possible")

        report = await run(plan, worker, policy="fifo", limit=2,
                           targets=("first", "join"), cancel_unused=True)
        self.assertEqual(started, ["first", "bad"])
        self.assertEqual(report.states["pending"], "cancelled")
        self.assertEqual(report.states["join"], "blocked")

    async def test_ready_priority_includes_parent_with_late_done_callback(self):
        plan = build_plan([
            Node("first", duration=100), Node("second"), Node("pending", duration=2),
            Node("child", ("second",), duration=60),
        ])

        async def worker(key, inputs):
            if key == "second":
                await asyncio.sleep(0)

        report = await run(plan, worker, limit=2, policy="critical")
        self.assertEqual(report.order, ("first", "second", "child", "pending"))

    async def test_base_exception_propagates_after_sibling_cleanup(self):
        class Abort(BaseException):
            pass

        plan = build_plan([Node("fatal"), Node("sibling")])
        probe = Probe(hold=("sibling",), errors={"fatal": Abort()})
        with self.assertRaises(Abort):
            await run(plan, probe.call)
        self.assertEqual(probe.cancelled, ["sibling"])
        self.check_cleanup(probe)

    async def test_fail_fast_preserves_success_settled_alongside_failure(self):
        plan = build_plan([Node("bad"), Node("good"), Node("queued")])
        probe = Probe(hold=("bad", "good"), errors={"bad": RuntimeError()})
        job = asyncio.create_task(run(plan, probe.call, policy="fifo", limit=2,
                                      fail_fast=True))
        await self.checkpoint(probe.start("bad"), probe.start("good"))
        probe.gates["bad"].set()
        probe.gates["good"].set()
        report = await asyncio.wait_for(job, 2)
        self.assertEqual(dict(report.states), {
            "bad": "failed", "good": "succeeded", "queued": "cancelled",
        })
        self.assertEqual(report.results(["good"]), ("good",))
        self.assertEqual(probe.cancelled, [])
        self.check_cleanup(probe)

    async def test_external_cancellation_during_suspended_cleanup(self):
        for origin in ("external", "fail_fast", "pruned", "timeout"):
            with self.subTest(origin=origin):
                entered = asyncio.Event()
                draining = asyncio.Event()
                release = asyncio.Event()
                cleaned = asyncio.Event()

                async def worker(key, inputs):
                    if key == "bad":
                        await entered.wait()
                        raise RuntimeError("injected failure")
                    entered.set()
                    try:
                        await asyncio.Event().wait()
                    finally:
                        draining.set()
                        await release.wait()
                        cleaned.set()

                nodes = [Node("live")]
                if origin in ("fail_fast", "pruned"):
                    nodes.extend([Node("bad"), Node("join", ("live", "bad"))])
                job = asyncio.create_task(run(
                    build_plan(nodes), worker,
                    targets=("join",) if origin == "pruned" else None,
                    cancel_unused=origin == "pruned",
                    fail_fast=origin == "fail_fast",
                    timeout=0.03 if origin == "timeout" else None))
                await self.checkpoint(entered)
                if origin == "external":
                    job.cancel()
                try:
                    await self.checkpoint(draining)
                    job.cancel()
                    # Deliver the outer cancellation while cleanup is still waiting.
                    await asyncio.sleep(0)
                finally:
                    release.set()
                with self.assertRaises(asyncio.CancelledError):
                    await asyncio.wait_for(job, 2)
                self.assertTrue(cleaned.is_set(), origin)

    async def test_timeout_cannot_be_converted_to_a_value_by_worker(self):
        async def suppress(key, inputs):
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                await asyncio.sleep(0)
                return "late"

        plan = build_plan([Node("stalled"), Node("consumer", ("stalled",))])
        report = await asyncio.wait_for(run(plan, suppress, timeout=0.03), 2)
        self.assertEqual(dict(report.states), {"stalled": "failed", "consumer": "blocked"})
        self.assertIsInstance(report.errors["stalled"], asyncio.TimeoutError)
        self.assertEqual(dict(report.values), {})

    async def test_filtered_priority_ignores_unselected_long_chain(self):
        plan = build_plan([
            Node("a"), Node("huge", ("a",), duration=100),
            Node("b"), Node("c", ("b",), duration=5),
            Node("output", ("a", "c")),
        ])
        probe = Probe()
        empty = await run(plan, probe.call, targets=())
        self.assertEqual(empty.results(), ())
        self.assertEqual(empty.order, ())
        report = await run(plan, probe.call, targets=("output",), limit=1)
        self.assertEqual(report.order, ("b", "c", "a", "output"))
        self.assertEqual(report.results(), ("a", "b", "c", "output"))
        self.assertNotIn("huge", probe.started)
        self.check_cleanup(probe)

    async def test_deep_blocking_and_backward_pruning_do_not_recurse(self):
        # One forward failure cone and an equally long, now unnecessary branch.
        depth = 1100
        nodes = [Node("bad"), Node("unused")]
        failed, unused = "bad", "unused"
        for i in range(depth):
            a, b = f"blocked-{i}", f"pruned-{i}"
            nodes.extend([Node(a, (failed,)), Node(b, (unused,))])
            failed, unused = a, b
        nodes.append(Node("join", (failed, unused)))
        probe = Probe(errors={"bad": RuntimeError()})
        report = await run(build_plan(nodes), probe.call, policy="fifo", limit=1,
                           targets=("join",), cancel_unused=True)
        self.assertEqual(probe.started, ["bad"])
        self.assertEqual(Counter(report.states.values()), {
            "failed": 1, "blocked": depth + 1, "cancelled": depth + 1,
        })
        self.assertEqual(report.states[failed], "blocked")
        self.assertEqual(report.states[unused], "cancelled")
        self.check_cleanup(probe)

    async def test_concurrent_reuse_of_a_plan_is_isolated(self):
        plan = build_plan([Node("leaf", ("root",)), Node("root")])
        first = Probe(hold=("root",))
        second = Probe(hold=("root",), outputs={"root": 17})
        cancelled = asyncio.create_task(run(plan, first.call))
        live = asyncio.create_task(run(plan, second.call))
        await self.checkpoint(first.start("root"), second.start("root"))
        cancelled.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(cancelled, 2)
        self.assertEqual(first.cancelled, ["root"])
        self.assertEqual(first.started, ["root"])
        self.assertEqual(second.active, 1)
        second.gates["root"].set()
        report = await asyncio.wait_for(live, 2)
        self.assertEqual(report.results(), ("leaf", 17))
        self.assertEqual(second.inputs["leaf"], {"root": 17})
        self.assertEqual(second.cancelled, [])
        self.check_cleanup(first)
        self.check_cleanup(second)

    async def test_retained_targets_include_requested_ancestors_and_repeats(self):
        plan = build_plan([
            Node("end", ("mid", "root")), Node("unused"),
            Node("root"), Node("mid", ("root",)),
        ])
        probe = Probe()
        report = await run(plan, probe.call, keep_intermediates=False,
                           targets=iter(("mid", "end", "mid")))
        self.assertEqual(tuple(report.states), ("end", "root", "mid"))
        self.assertEqual(tuple(report.values), ("end", "mid"))
        self.assertEqual(report.results(), ("mid", "end", "mid"))
        self.assertEqual(probe.inputs["end"], {"mid": "mid", "root": "root"})
        with self.assertRaises(KeyError):
            report.results(["root"])

    async def test_blocked_consumer_preserves_input_for_later_consumer(self):
        plan = build_plan([
            Node("lost", ("shared", "bad")), Node("kept", ("shared", "later")),
            Node("shared"), Node("bad"), Node("later"),
        ])
        for targets in (None, ("kept", "lost")):
            with self.subTest(targets=targets):
                probe = Probe(errors={"bad": ValueError()})
                report = await run(plan, probe.call, policy="fifo", limit=1,
                                   targets=targets, cancel_unused=True,
                                   keep_intermediates=False)
                self.assertEqual(report.order, ("shared", "bad", "later", "kept"))
                self.assertEqual(report.states["lost"], "blocked")
                self.assertEqual(probe.inputs["kept"]["shared"], "shared")
                self.assertEqual(dict(report.values), {"kept": "kept"})
                with self.assertRaises(KeyError) as missing:
                    report.results()
                self.assertEqual(missing.exception.args, ("lost",))

        # A fail-fast stop leaves shared's value copied by neither consumer.
        probe = Probe(errors={"bad": ValueError()})
        report = await run(plan, probe.call, policy="fifo", limit=1,
                           fail_fast=True, keep_intermediates=False)
        self.assertEqual(report.order, ("shared", "bad"))
        self.assertEqual(report.states["shared"], "succeeded")
        self.assertEqual(dict(report.values), {})

    async def test_sink_retention_releases_unreferenced_value_before_run_ends(self):
        class Payload:
            pass

        # Only a weak reference escapes. An extra edge separates the last
        # consumer from observation. No collection deadline or sleep is needed.
        seen = []

        async def worker(key, inputs):
            if key == "source":
                value = Payload()
                seen.append(weakref.ref(value))
                return value
            if key == "consume":
                return inputs["source"] is seen[0]()
            if key == "inspect":
                gc.collect()
                return seen[0]() is None
            return 7 if any(inputs.values()) else 0

        plan = build_plan([
            Node("inspect", ("hop",)), Node("output", ("hop",)),
            Node("hop", ("consume",)), Node("consume", ("source",)), Node("source"),
        ])
        report = await run(plan, worker, keep_intermediates=False)
        self.assertEqual(tuple(report.values), ("inspect", "output"))
        self.assertEqual(report.results(), (True, 7))


if __name__ == "__main__":
    unittest.main()
