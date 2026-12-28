"""Calibrate interchangeable pure implementations on complete example jobs."""
from __future__ import annotations

from time import perf_counter_ns
from typing import NamedTuple

from .accelerator import _function, _stamp


class Timing(NamedTuple):
    """One sample and method. An empty tuple means the method declined."""

    sample: int
    group: object
    name: str
    ns: tuple[int, ...]


class Decision(NamedTuple):
    """Selected implementation name for a group of jobs."""

    group: object
    name: str


def _twice_median(ns):
    ordered = sorted(ns)
    n = len(ordered)
    return ordered[(n - 1) // 2] + ordered[n // 2]


def _pick(rows, min_gain, max_loss):
    """Use total time saved, with a guard for each individual sample."""
    baseline = [_twice_median(row["reference"]) for row in rows]
    reference = best = sum(baseline)
    winner = "reference"
    for name in rows[0]:
        if name == "reference" or any(not row[name] for row in rows):
            continue
        times = [_twice_median(row[name]) for row in rows]
        total = sum(times)
        if total >= best or 100 * total > (100 - min_gain) * reference:
            continue
        if any(100 * t > (100 + max_loss) * r for t, r in zip(times, baseline)):
            continue
        best, winner = total, name
    return winner


def _benchmark(sample, index, methods, rounds, clock):
    # Measure dispatch and computation. Compare after each clock stops. A
    # declined warm-up disqualifies this method throughout the sample's group.
    row = {name: [] for name in methods}
    expected = _stamp(methods["reference"](sample))
    active = ["reference"]
    for name, function in methods.items():
        if name == "reference":
            continue
        result = function(sample)
        if result is not NotImplemented:
            if _stamp(result) != expected:
                raise AssertionError(f"{name!r} disagreed on sample {index}")
            active.append(name)
        del result
    n = len(active)
    if rounds is None:
        # A complete Williams design balances positions and neighboring
        # methods. An odd width also needs the reversed square.
        cycle = n if n % 2 == 0 else 2 * n
        rounds = ((4 + cycle - 1) // cycle) * cycle
    first = [0]
    for i in range(1, n):
        first.append((i + 1) // 2 if i % 2 else -(i // 2))
    for order in range(rounds):
        offset = (index + order) % n
        reverse = n % 2 and (order // n) % 2
        slots = reversed(first) if reverse else first
        for pos in slots:
            name = active[(pos + offset) % n]
            function = methods[name]
            start = clock()
            result = function(sample)
            elapsed = clock() - start
            if elapsed < 0:
                raise RuntimeError("the calibration clock moved backwards")
            if result is NotImplemented or _stamp(result) != expected:
                raise AssertionError(f"{name!r} changed its answer on sample {index}")
            row[name].append(elapsed)
            del result
    return row


def _methods(reference, alternatives):
    if type(alternatives) is not dict:
        raise TypeError("alternatives must be a plain dictionary")
    if not alternatives:
        raise ValueError("supply at least one alternative")
    methods = {"reference": _function(reference)}
    for name, function in alternatives.items():
        if type(name) is not str:
            raise TypeError("method names must be plain strings")
        if not name or name == "reference":
            raise ValueError("method names must be nonempty and cannot be 'reference'")
        methods[name] = _function(function)
    return methods


class Tuned:
    """Fixed dispatch rules, group labels, timing samples and selected functions."""

    __slots__ = ("_group", "_chosen", "_reference", "_verify", "_timings",
                 "_decisions", "_elapsed")

    def __init__(self, reference, alternatives, samples, *, group, rounds, min_gain,
                 max_loss, verify, clock=perf_counter_ns):
        start = clock()
        self._group = None if group is None else _function(group)
        methods = _methods(reference, alternatives)
        self._reference = reference
        self._verify = verify
        if rounds is not None and type(rounds) is not int:
            raise TypeError("rounds must be a plain integer or None")
        if type(min_gain) is not int or type(max_loss) is not int:
            raise TypeError("percentages must be plain integers")
        if (rounds is not None and rounds < 1) or not 0 <= min_gain <= 100 or max_loss < 0:
            raise ValueError("invalid rounds or percentage guard")

        grouped = {}
        timings = []
        for index, sample in enumerate(samples):
            label = None if group is None else group(sample)
            key = _stamp(label)
            row = _benchmark(sample, index, methods, rounds, clock)
            canonical, members = grouped.setdefault(key, (label, []))
            members.append(row)
            for name, ns in row.items():
                timings.append(Timing(index, canonical, name, tuple(ns)))
        if not grouped:
            raise ValueError("at least one calibration sample is required")
        self._chosen = {}
        decisions = []
        for key, (label, rows) in grouped.items():
            name = _pick(rows, min_gain, max_loss)
            self._chosen[key] = (name, methods[name])
            decisions.append(Decision(label, name))
        self._decisions = tuple(decisions)
        self._timings = tuple(timings)
        self._elapsed = clock() - start

    @classmethod
    def restore(cls, reference, alternatives, data, *, revision, group, verify):
        """Bind previously measured choices to the supplied functions."""
        from ._profile import load
        group = None if group is None else _function(group)
        methods = _methods(reference, alternatives)
        decisions = load(data, revision, group is not None, methods)
        instance = cls.__new__(cls)
        instance._group, instance._reference, instance._verify = group, reference, verify
        instance._chosen = {_stamp(key): (name, methods[name]) for key, name in decisions}
        instance._decisions = tuple(Decision(*pair) for pair in decisions)
        instance._timings = ()
        instance._elapsed = 0
        return instance

    def profile(self, revision):
        """Return reusable JSON bytes with group labels and chosen method names."""
        from ._profile import dump
        return dump(self._decisions, revision, self._group is not None)

    @property
    def elapsed_ns(self):
        """Entire calibration, including warm-ups, selection and comparisons."""
        return self._elapsed

    @property
    def timings(self):
        return self._timings

    @property
    def decisions(self):
        return self._decisions

    def _method(self, job):
        key = None if self._group is None else _stamp(self._group(job))
        return self._chosen.get(key)

    def name_for(self, job):
        """The preferred method. It may still decline an individual job."""
        pair = self._method(job)
        return "reference" if pair is None else pair[0]

    def apply(self, job):
        """Run one fresh job with a fallback for unknown or declined inputs."""
        pair = self._method(job)
        if pair is None or pair[0] == "reference":
            return self._reference(job)
        result = pair[1](job)
        if result is NotImplemented:
            return self._reference(job)
        if self._verify and _stamp(result) != _stamp(self._reference(job)):
            raise AssertionError(f"{pair[0]!r} disagreed on a new job")
        return result

    __call__ = apply
