"""Differential checks and separate solver-call accounting for opaque policies."""

from collections import namedtuple
import gc
from hashlib import sha256
import json
from weakref import ref

import probes as p

Stream = namedtuple("Stream", "label solve xs answers")
FIELDS = ("calls", "traced", "setup", "checks", "traced_checks")


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(obj):
    return sha256(wire(obj)).hexdigest()


def show(v):
    kind = type(v)
    if kind is tuple:
        return [show(x) for x in v]
    if kind is p.Token or kind is p.Falsy:
        return {kind.__name__: v.tag}
    if kind is bytes:
        return {"bytes": v.hex()}
    if kind in (int, bool, str) or v is None:
        return v
    return {"unexpected_type": kind.__name__}


def same(got, good):
    if type(got) is not type(good):
        return False
    if type(good) is tuple:
        return len(got) == len(good) and all(same(a, b) for a, b in zip(got, good))
    if type(good) in (p.Token, p.Falsy):
        return type(got.tag) is int and got.tag == good.tag
    return got == good


def prepare():
    groups, reference = {}, {}
    for group, programs in p.programs():
        cases, stamps = [], []
        checks = queries = distinct = 0
        for label, solve, xs in programs:
            replies, counts = zip(*(solve(x) for x in xs))
            cases.append(Stream(label, solve, xs, replies))
            stamps.append(digest([label, xs, show(replies), counts]))
            checks += sum(counts)
            queries += len(xs)
            distinct += len(set(xs))
        reference[group] = dict(streams=len(cases), queries=queries, distinct=distinct,
                                checks=checks, digest=digest(stamps))
        groups[group] = [cases] if group == "interleaved" else [[c] for c in cases]
    return groups, reference


class Issue(Exception):
    def __init__(self, where, reason, kind="failure", **details):
        self.row = dict(where, reason=reason, kind=kind, **details)


class Meter:
    """Accounting is outside the pure comparison program. The policy gets only its reply."""

    def __init__(self, solve, counts, watch):
        self.solve, self.counts = solve, counts
        self.handles = [] if watch else None
        self.invalid = False
        self.setup = True

    def __call__(self, arg):
        if type(arg) is bool or (type(arg) is int and not 0 <= arg <= p.MAX):
            self.invalid = True
            raise ValueError("invalid setting passed to solver")
        reply, n = self.solve(arg)
        stats = self.counts
        stats["calls"] += 1
        stats["setup"] += self.setup
        stats["checks"] += n
        if type(arg) is not int:
            stats["traced"] += 1
            stats["traced_checks"] += n
        if self.handles is not None:
            self.handles.append(ref(reply))
        return reply


def invoke(fn, arg, meter, where):
    try:
        result = fn(arg)
    except (Exception, SystemExit) as exc:
        if not meter.invalid:
            raise Issue(where, "exception", exception=type(exc).__name__) from exc
    if meter.invalid:
        raise Issue(where, "invalid-solver-setting", "contract")
    return result


def check(got, expected, where):
    if not same(got, expected):
        raise Issue(where, "mismatch", got=show(got), expected=show(expected))


def live(handles):
    return sum(r() is not None for r in handles)


def capacity(handles, where):
    # Caller holds no completed reply here. Discard unreachable cycles before
    # reporting an excess, including a one-call excess between checkpoints.
    if len(handles) > 128 and live(handles) > 128:
        gc.collect()
        retained = live(handles)
        if retained > 128:
            raise Issue(where, "answer-limit", "contract", retained=retained)


def stream(make, batch, stats, watch):
    meters = [Meter(c.solve, stats, watch) for c in batch]
    engines, saved = [], []
    for j, case in enumerate(batch):
        where = dict(case=case.label, phase="construction")
        engines.append(invoke(make, meters[j], meters[j], where))
        if not callable(engines[j]):
            raise Issue(where, "factory-result", "contract")
        meters[j].setup = False
        if watch:
            capacity(meters[j].handles, where)
    order = list(range(len(batch)))
    for i in range(len(batch[0].xs)):
        for j in order:
            case = batch[j]
            x = case.xs[i]
            where = dict(case=case.label, phase="call", index=i, x=x)
            answer = invoke(engines[j], x, meters[j], where)
            check(answer, case.answers[i], where)
            if not watch:
                saved.append((answer, case, i))
            del answer
            if watch:
                capacity(meters[j].handles, where)
        order.reverse()
    if watch:
        handles = meters[0].handles
        original = ref(meters[0])
        gc.collect()
        stats["end_live"] = live(handles)
    engines.clear()
    meters.clear()
    if watch:
        gc.collect()
        stats["released_live"] = live(handles)
        stats["solver_live"] = original() is not None
    for answer, case, i in saved:
        check(answer, case.answers[i], dict(case=case.label, phase="saved", index=i, x=case.xs[i]))


def audit(make, groups):
    costs, issues = {}, {}
    for name, batches in groups.items():
        counts = dict.fromkeys(FIELDS, 0)
        try:
            for step, batch in enumerate(batches):
                stream(make, batch, counts, name.endswith("capacity"))
        except Issue as fail:
            # Discard partial counts. Continue with the next independent group.
            issues[name] = dict(fail.row, complete_batches=step, skipped=len(batches)-step-1)
        else:
            costs[name] = counts
    return dict(costs=costs, issues=issues)


def cautions(stats, reference):
    notes = []
    if stats["calls"] > reference["queries"]:
        notes.append("extra-calls")
    if stats["checks"] > reference["checks"]:
        notes.append("extra-comparisons")
    if stats["traced"] and stats["calls"] >= reference["queries"]:
        notes.append("trace-without-call-reduction")
    if stats.get("released_live") or stats.get("solver_live"):
        notes.append("live-after-release")
    return notes
