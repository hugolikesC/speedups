"""Bounded scheduling and batch-local coalescing for explicit pure operations."""
from __future__ import annotations

import asyncio
import inspect
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from queue import SimpleQueue
from dataclasses import dataclass, field
from typing import Callable, Mapping, Sequence

if __package__:
    from .graph import PlanError, plan
    from .identity import key_encoder, validate_json
else:
    from graph import PlanError, plan
    from identity import key_encoder, validate_json

__all__ = ("Batch", "Job", "Operation", "PlanError", "Ref", "Result", "Scope", "dispatch", "dispatch_async")


@dataclass(frozen=True, slots=True)
class Scope:
    """An opaque, trusted description of the data and execution context."""
    scope: str = "local"
    namespace: str = "default"
    environment: str = "process"


@dataclass(frozen=True, slots=True)
class Operation:
    """A registered function accepting one dictionary and returning a JSON value.

    Purity is an explicit contract. A pure operation is safe to run concurrently.
    Reuse requires deterministic outcomes for equal inputs within one epoch.
    """
    function: Callable[[dict], object]
    pure: bool = False
    version: str = "1"
    exclusive: bool = False
    order_insensitive: bool = False
    reuse: bool = True


@dataclass(frozen=True, slots=True)
class Ref:
    """Copy a prior result, optionally following object keys and list indices."""
    source: str
    path: tuple[str | int, ...] = ()


@dataclass(frozen=True, slots=True)
class Job:
    """A logical job. Bindings supply additional top-level argument fields."""
    id: str
    name: str
    arguments: dict = field(default_factory=dict)
    depends_on: tuple[str, ...] = ()
    bindings: dict[str, Ref] = field(default_factory=dict)
    cost: int = 1


@dataclass(frozen=True, slots=True)
class Result:
    id: str
    value: object
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


@dataclass(frozen=True, slots=True)
class Batch:
    """Counts partition the submitted jobs, including errors and skips."""
    results: tuple[Result, ...]
    executed: int
    reused: int
    skipped: int


def _text(s: object) -> None:
    if type(s) is not str or not s.strip():
        raise PlanError("expected a nonblank string identifier")
    s.encode("utf-8")


def _copy_tree(root):
    """Copy a validated JSON tree, eliminating accidental container aliasing."""
    if type(root) not in (dict, list):
        return root
    copy = type(root)()
    pending = [(root, copy)]
    while pending:
        src, dst = pending.pop()
        obj = type(src) is dict
        for k, v in (src.items() if obj else enumerate(src)):
            if type(v) in (dict, list):
                child = type(v)()
                pending.append((v, child))
            else:
                child = v
            if obj:
                dst[k] = child
            else:
                dst.append(child)
    return copy


def _prepare(jobs, registry, scope, asynchronous, deduplicate):
    if type(scope) is not Scope:
        raise PlanError("scope must be a Scope")
    for label in (scope.scope, scope.namespace, scope.environment):
        _text(label)
    functions = dict(registry)
    encoders, interned, static_keys = {}, {}, []
    rows, ops, args, bindings, costs = [], [], [], [], []
    for job in jobs:
        if type(job) is not Job:
            raise PlanError("expected a Job")
        _text(job.id)
        _text(job.name)
        op = functions.get(job.name)
        if job.name not in encoders:
            if type(op) is not Operation or not callable(op.function):
                raise PlanError(f"job {len(rows)} has no registered operation")
            _text(op.version)
            if any(type(x) is not bool for x in (op.pure, op.exclusive, op.reuse,
                                                 op.order_insensitive)):
                raise PlanError("operation flags must be booleans")
            methods = (op.function, getattr(op.function, "__call__", None))
            if any(inspect.isasyncgenfunction(fn) for fn in methods):
                raise PlanError("asynchronous generators are unsupported")
            if any(inspect.iscoroutinefunction(fn) for fn in methods) != asynchronous:
                raise PlanError("use dispatch for sync functions and dispatch_async for async def")
            encoders[job.name] = None
            if deduplicate and op.pure and op.reuse and not op.exclusive:
                encoders[job.name] = key_encoder(
                    job.name, op.version, scope.scope, scope.namespace, scope.environment,
                    order_insensitive=op.order_insensitive)
        if type(job.cost) is not int or job.cost < 1:
            raise PlanError("cost must be a positive integer")
        if type(job.arguments) is not dict or type(job.bindings) is not dict:
            raise PlanError("arguments and bindings must be dictionaries")
        # Encoding also validates the tree. Reuse that traversal for static
        # jobs, sharing only immutable key bytes. Admission and result reuse
        # still wait for each job's dependencies and current barrier interval.
        encoder = encoders[job.name]
        if encoder is not None and not job.bindings:
            key = encoder(job.arguments)
            static_keys.append(interned.setdefault(key, key))
        else:
            validate_json(job.arguments)
            static_keys.append(None)
        if type(job.depends_on) not in (tuple, list):
            raise PlanError("depends_on must be a list or tuple")
        deps = list(job.depends_on)
        for d in deps:
            _text(d)
        seen = set(deps)
        refs = []
        for name, ref in job.bindings.items():
            _text(name)
            if name in job.arguments or type(ref) is not Ref:
                raise PlanError("bindings require new fields and Ref values")
            _text(ref.source)
            if type(ref.path) is not tuple:
                raise PlanError("Ref.path must be a tuple")
            for key in ref.path:
                if type(key) is str:
                    validate_json(key)
                elif type(key) is not int or key < 0:
                    raise PlanError("path keys must be strings or nonnegative indices")
            if ref.source not in seen:
                deps.append(ref.source)
                seen.add(ref.source)
            refs.append((name, ref))
        rows.append({"id": job.id, "pure": op.pure, "exclusive": op.exclusive,
                     "depends_on": deps})
        args.append(_copy_tree(job.arguments))
        bindings.append(refs)
        ops.append(op)
        costs.append(job.cost)
    return plan(rows), ops, args, bindings, tuple(costs), encoders, static_keys


def _extract(value, path):
    for key in path:
        if type(key) is str and type(value) is dict:
            value = value[key]
        elif type(key) is int and type(value) is list:
            value = value[key]
        else:
            raise KeyError("incompatible result path")
    return _copy_tree(value)


def _outcome(value):
    try:
        validate_json(value)
        return _copy_tree(value), None
    except (TypeError, ValueError, RuntimeError):
        # An invalid value may be a coroutine already owned by another task.
        # Reject it without taking over its lifecycle.
        return None, "invalid_result"


def _run(op, args):
    try:
        value = op.function(args)
    except Exception:
        return None, "operation_failed"
    return _outcome(value)


async def _run_async(op, args, gate=None):
    if gate is not None and gate.cancelled():
        raise asyncio.CancelledError
    try:
        value = await op.function(args)
    except Exception:
        return None, "operation_failed"
    return _outcome(value)


class _Coordinator:
    """The calling thread or coroutine is the sole owner of this state."""

    def __init__(self, jobs, registry, workers, scope, deduplicate, prioritize, asynchronous):
        if type(workers) is not int or workers < 1:
            raise PlanError("workers must be a positive integer")
        if type(deduplicate) is not bool or type(prioritize) is not bool:
            raise PlanError("dispatcher flags must be booleans")
        self.jobs = tuple(jobs)
        prepared = _prepare(self.jobs, registry, scope, asynchronous, deduplicate)
        self.dag, self.ops, self.args, self.refs, costs, self.encoders, self.keys = prepared
        self.frontier = self.dag.frontier(costs if prioritize else None)
        self.position = {s: i for i, s in enumerate(self.dag.ids)}
        self.results = [None] * len(self.jobs)
        self.memo = {}
        self.groups = {}
        self.executed = self.reused = self.skipped = 0
        self.failed = self.aborted = False

    def finish(self, i, outcome, copy=False):
        value, error = outcome
        if error is not None:
            self.failed = True
            if self.dag.exclusive[i]:
                self.aborted = True
        self.results[i] = Result(self.dag.ids[i], _copy_tree(value) if copy else value, error)
        self.frontier.finish(i)

    def skip(self, i, error):
        self.skipped += 1
        self.finish(i, (None, error))

    def take(self):
        """Consume logical skips and memo hits, then return a physical job."""
        while self.frontier.available:
            i, = self.frontier.take(1)
            if self.dag.exclusive[i]:
                self.memo.clear()
                if self.failed:
                    self.aborted = True
            if self.aborted:
                self.skip(i, "aborted")
                continue
            if any(not self.results[p].ok for p in self.dag.explicit[i]):
                self.skip(i, "dependency_failed")
                continue
            try:
                for name, ref in self.refs[i]:
                    src = self.results[self.position[ref.source]].value
                    self.args[i][name] = _extract(src, ref.path)
            except (IndexError, KeyError):
                self.skip(i, "invalid_binding")
                continue

            # A key always names the first logical job with these resolved
            # inputs. It remains valid only through the current barrier interval.
            encoder = self.encoders[self.jobs[i].name]
            if encoder is not None:
                key = self.keys[i] if self.keys[i] is not None else encoder(self.args[i])
                self.keys[i] = None
                first = self.memo.get(key)
                if first is not None:
                    self.reused += 1
                    r = self.results[first]
                    if r is None:
                        self.groups[first].append(i)
                    else:
                        self.finish(i, (r.value, r.error), copy=True)
                    continue
                self.memo[key] = i

            self.executed += 1
            self.groups[i] = []
            return i
        return None

    def complete(self, first, outcome):
        self.finish(first, outcome)
        for i in self.groups.pop(first):
            self.finish(i, outcome, copy=True)

    def batch(self):
        if not self.frontier.done:
            raise RuntimeError("no runnable job in a validated graph")
        return Batch(tuple(self.results), self.executed, self.reused, self.skipped)


def dispatch(
    jobs: Sequence[Job],
    registry: Mapping[str, Operation],
    *,
    workers: int = 4,
    scope: Scope = Scope(),
    deduplicate: bool = True,
    prioritize: bool = False,
) -> Batch:
    """Validate and run one synchronous batch. Unmarked work is exclusive.

    Independent pure jobs can overlap. Explicit dependencies require success.
    A failure allows independent peers in the current pure region to finish
    and prevents any subsequent exclusive work or later regions from starting.
    A coalesced invocation shares its outcome, including an error code.
    """
    state = _Coordinator(jobs, registry, workers, scope, deduplicate, prioritize, False)
    running = {}
    completions = SimpleQueue()
    pool = ThreadPoolExecutor(max_workers=workers) if workers > 1 else nullcontext()
    with pool as executor:
        while not state.frontier.done:
            while len(running) < workers:
                i = state.take()
                if i is None:
                    break
                # A sole runnable job can execute inline. This avoids a thread
                # handoff on serial chains, including every exclusive barrier.
                if workers == 1 or (not running and not state.frontier.available):
                    state.complete(i, _run(state.ops[i], state.args[i]))
                else:
                    future = executor.submit(_run, state.ops[i], state.args[i])
                    running[future] = i
                    future.add_done_callback(completions.put)
            if not running:
                break
            future = completions.get()
            state.complete(running.pop(future), future.result())
    return state.batch()


async def dispatch_async(
    jobs: Sequence[Job],
    registry: Mapping[str, Operation],
    *,
    workers: int = 4,
    scope: Scope = Scope(),
    deduplicate: bool = True,
    prioritize: bool = False,
) -> Batch:
    """Run async def handlers with the same dependency and reuse rules.

    At most workers physical invocations are active. Cancellation propagates
    after outstanding child tasks have been cancelled and awaited.
    """
    state = _Coordinator(jobs, registry, workers, scope, deduplicate, prioritize, True)
    running = {}
    completions = asyncio.Queue()
    try:
        while not state.frontier.done:
            while len(running) < workers:
                i = state.take()
                if i is None:
                    break
                # Always isolate a handler from the caller's cancellation.
                # Even if a sole handler suppresses its own CancelledError,
                # a cancelled coordinator must never proceed to later writes.
                # A barrier runs alone. Await its gate directly, so cancellation
                # immediately marks it closed even before the coordinator resumes.
                gate = asyncio.get_running_loop().create_future() if state.dag.exclusive[i] else None
                task = asyncio.create_task(_run_async(state.ops[i], state.args[i], gate))
                running[task] = i
                if gate is None:
                    task.add_done_callback(completions.put_nowait)
                else:
                    def release(_, gate=gate):
                        if not gate.done():
                            gate.set_result(None)

                    task.add_done_callback(release)
                    await gate
                    state.complete(running.pop(task), task.result())
            if not running:
                break
            task = await completions.get()
            state.complete(running.pop(task), task.result())
    finally:
        if running:
            for task in running:
                task.cancel()
            # Further cancellations of the coordinator must not interrupt
            # already-running child cleanup. The original exception propagates.
            drain = asyncio.gather(*running, return_exceptions=True)
            while not drain.done():
                try:
                    await asyncio.shield(drain)
                except asyncio.CancelledError:
                    continue
    return state.batch()
