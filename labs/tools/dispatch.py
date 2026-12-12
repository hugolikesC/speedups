"""Bounded scheduling and batch-local coalescing for explicit pure operations."""
from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import nullcontext
from dataclasses import dataclass, field
from typing import Callable, Mapping, Sequence

if __package__:
    from .graph import PlanError, plan
    from .identity import call_key, validate_json
else:
    from graph import PlanError, plan
    from identity import call_key, validate_json

__all__ = ("Batch", "Job", "Operation", "PlanError", "Ref", "Result", "Scope", "dispatch")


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
    validate_json(s)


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


def _prepare(jobs, registry, scope):
    if type(scope) is not Scope:
        raise PlanError("scope must be a Scope")
    for label in (scope.scope, scope.namespace, scope.environment):
        _text(label)
    functions = dict(registry)
    rows, ops, args, bindings, costs = [], [], [], [], []
    for job in jobs:
        if type(job) is not Job:
            raise PlanError("expected a Job")
        _text(job.id)
        _text(job.name)
        op = functions.get(job.name)
        if type(op) is not Operation or not callable(op.function):
            raise PlanError(f"job {len(rows)} has no registered operation")
        _text(op.version)
        if any(type(x) is not bool for x in (op.pure, op.exclusive, op.reuse,
                                             op.order_insensitive)):
            raise PlanError("operation flags must be booleans")
        if type(job.cost) is not int or job.cost < 1:
            raise PlanError("cost must be a positive integer")
        if type(job.arguments) is not dict or type(job.bindings) is not dict:
            raise PlanError("arguments and bindings must be dictionaries")
        validate_json(job.arguments)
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
    return plan(rows), ops, args, bindings, tuple(costs)


def _extract(value, path):
    for key in path:
        if type(key) is str and type(value) is dict:
            value = value[key]
        elif type(key) is int and type(value) is list:
            value = value[key]
        else:
            raise KeyError("incompatible result path")
    return _copy_tree(value)


def _run(op, args):
    try:
        value = op.function(args)
    except Exception:
        return None, "operation_failed"
    try:
        validate_json(value)
        return _copy_tree(value), None
    except (TypeError, ValueError, RuntimeError):
        return None, "invalid_result"


def dispatch(
    jobs: Sequence[Job],
    registry: Mapping[str, Operation],
    *,
    workers: int = 4,
    scope: Scope = Scope(),
    deduplicate: bool = True,
    prioritize: bool = False,
) -> Batch:
    """Validate and run one batch. The default for unmarked work is exclusive.

    Independent pure jobs can overlap. Explicit dependencies require success.
    A failure allows independent peers in the current pure region to finish
    and prevents any subsequent exclusive work or later regions from starting.
    A coalesced invocation shares its outcome, including an error code.
    """
    if type(workers) is not int or workers < 1:
        raise PlanError("workers must be a positive integer")
    if type(deduplicate) is not bool or type(prioritize) is not bool:
        raise PlanError("dispatcher flags must be booleans")
    jobs = tuple(jobs)
    dag, ops, args, refs, costs = _prepare(jobs, registry, scope)
    frontier = dag.frontier(costs if prioritize else None)
    position = {s: i for i, s in enumerate(dag.ids)}
    results = [None] * len(jobs)
    memo = {}
    groups = {}
    executed = reused = skipped = 0
    failed = aborted = False

    def finish(i, outcome, copy=False):
        nonlocal failed, aborted
        value, error = outcome
        if error is not None:
            failed = True
            if dag.exclusive[i]:
                aborted = True
        results[i] = Result(dag.ids[i], _copy_tree(value) if copy else value, error)
        frontier.finish(i)

    def skip(i, error):
        nonlocal skipped
        skipped += 1
        finish(i, (None, error))

    # Only the coordinator mutates the DAG, memo and result slots. Each key
    # points to the first logical job, whether running or already finished.
    running = {}
    concurrent = workers > 1 and len(jobs) > 1
    pool = ThreadPoolExecutor(max_workers=workers) if concurrent else nullcontext()
    with pool as executor:
        while not frontier.done:
            while frontier.available and len(running) < workers:
                i, = frontier.take(1)
                op = ops[i]
                if dag.exclusive[i]:
                    memo.clear()
                    if failed:
                        aborted = True
                if aborted:
                    skip(i, "aborted")
                    continue
                if any(not results[p].ok for p in dag.explicit[i]):
                    skip(i, "dependency_failed")
                    continue
                try:
                    for name, ref in refs[i]:
                        args[i][name] = _extract(results[position[ref.source]].value, ref.path)
                except (IndexError, KeyError):
                    skip(i, "invalid_binding")
                    continue

                if deduplicate and op.reuse and not dag.exclusive[i]:
                    key = call_key(jobs[i].name, op.version, scope.scope, scope.namespace,
                                   scope.environment, args[i],
                                   order_insensitive=op.order_insensitive)
                    first = memo.get(key)
                    if first is not None:
                        reused += 1
                        r = results[first]
                        if r is None:
                            groups[first].append(i)
                        else:
                            finish(i, (r.value, r.error), copy=True)
                        continue
                    memo[key] = i

                executed += 1
                if not concurrent or dag.exclusive[i]:
                    finish(i, _run(op, args[i]))
                else:
                    groups[i] = []
                    running[executor.submit(_run, op, args[i])] = i

            if running:
                complete, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in complete:
                    first = running.pop(future)
                    outcome = future.result()
                    finish(first, outcome)
                    for i in groups.pop(first):
                        finish(i, outcome, copy=True)
            elif not frontier.done and not frontier.available:
                raise RuntimeError("no runnable job in a validated graph")

    return Batch(tuple(results), executed, reused, skipped)
