"""Audit timed scheduling against rational priorities and a scripted clock.

At any completed turn boundary, write C_i for observed charges and M_i for
the largest charge of method i. Just before i's last turn, its C_i / w_i
was no larger than j's, which can only increase. Add at most M_i for that
last turn. Summing over i other than j and adding C_j gives

    sum(C_i) <= C_j * sum(w_i) / w_j + sum(M_i for i != j).

This holds for every j, including ones not yet started. It says nothing
about the elapsed time outside charged turns or a hypothetical solo run.
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from random import Random
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from speedups import WorkLimitExceeded, timed_race

_scheduler = import_module("speedups.race")


@dataclass(frozen=True)
class Job:
    steps: tuple[int, ...]
    weight: int = 1
    setup: int = 0
    cleanup: int = 0
    repeat: bool = False  # repeat the recorded costs forever, with a finite limit


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def verify_bounds(weights, charged, largest, last, current):
    total, shares = sum(charged), sum(weights)
    overhead = sum(largest)
    for j, weight in enumerate(weights):
        rhs = shares * charged[j] + weight * (overhead - largest[j])
        require(total * weight <= rhs, "charge bound failed")
    # A stronger check for the most recent method. Every other method had
    # its last turn before this one. Its actual last charge suffices.
    j = current
    rhs = ((shares - weights[j]) * (charged[j] - last[j])
           + weights[j] * (sum(last) - last[j]))
    require((total - charged[j]) * weights[j] <= rhs, "last-turn bound failed")


def exercise(jobs, quantum, limit, stats):
    labels = tuple(f"job{len(jobs)-i}" for i in range(len(jobs)))
    weights = [j.weight for j in jobs]
    supplied = {name: w for name, w in zip(labels, weights) if w != 1}
    token = object()
    start_ns = (1 << 100) + 7
    now = start_ns
    started, closed, trace, samples = [], [], [], []
    cap = limit if limit is not None else sum(len(j.steps) for j in jobs)

    def clock():
        samples.append((now, len(trace)))
        return now

    def work(i):
        nonlocal now
        job = jobs[i]
        try:
            while True:
                for n, elapsed in enumerate(job.steps, 1):
                    require(len(trace) < cap, "extra generator advance")
                    trace.append(i)
                    now += elapsed
                    if not job.repeat and n == len(job.steps):
                        return token
                    yield
        finally:
            closed.append(i)
            now += job.cleanup

    def factory(i):
        nonlocal now
        started.append(i)
        now += jobs[i].setup
        return work(i)

    methods = {name: (lambda i=i: factory(i)) for i, name in enumerate(labels)}
    with patch.object(_scheduler, "perf_counter_ns", clock):
        try:
            result = timed_race(methods, weights=supplied, quantum=quantum, limit=limit)
            record = result.counts
        except WorkLimitExceeded as err:
            result, record = None, err.counts

    # Reconstruct turns from the clock samples rather than running a second
    # copy of the scheduling loop. Compare priorities using exact fractions.
    counts, charged, largest, last = [[0] * len(jobs) for _ in range(4)]
    require(len(samples) % 2 == 0, "unpaired clock read")
    first_seen = []
    previous, cursor, winner = start_ns, 0, None
    for (begin_ns, begin), (end_ns, end) in zip(samples[::2], samples[1::2]):
        require(winner is None, "advanced after a return")
        require(begin == cursor < end and begin_ns == previous, "gap between turns")
        priority = [Fraction(c, w) for c, w in zip(charged, weights)]
        i = priority.index(min(priority))
        job = jobs[i]
        advances = min(quantum, cap - begin)
        offset = counts[i]
        if not job.repeat:
            advances = min(advances, len(job.steps) - offset)
        require(end - begin == advances and trace[begin:end] == [i] * advances,
                "wrong candidate, tie, turn length or budget")
        elapsed = 0
        if offset == 0:
            first_seen.append(i)
            elapsed += job.setup
        elapsed += sum(job.steps[x % len(job.steps)] for x in range(offset, offset + advances))
        counts[i] += advances
        if not job.repeat and counts[i] == len(job.steps):
            winner = i
            elapsed += job.cleanup  # the winning finally runs inside next()
        require(end_ns - begin_ns == elapsed, "incorrect timed region")
        last[i] = max(1, elapsed)
        charged[i] += last[i]
        largest[i] = max(largest[i], last[i])
        verify_bounds(weights, charged, largest, last, i)
        stats["turns"] += 1
        stats["bounds"] += len(jobs)
        cursor, previous = end, end_ns

    require(cursor == len(trace), "untimed advances")
    require(record == tuple(zip(labels, counts)), "wrong step counts")
    require(started == first_seen, "wrong factory order")
    expected_close = [i for i in reversed(first_seen) if i != winner]
    if winner is not None:
        expected_close.insert(0, winner)
    require(closed == expected_close, "wrong cleanup order")
    if winner is None:
        require(result is None and cursor == limit, "bad interruption")
        stats["interrupted"] += 1
    else:
        require(result is not None and result.winner == labels[winner], "wrong winner")
        require(result.value is token and result.total == cursor, "wrong result")
        require(result.charged_ns == tuple(zip(labels, charged)), "wrong charges")
        require(result.largest_turn_ns == tuple(zip(labels, largest)), "wrong largest turns")
        stats["finished"] += 1


def verify(rounds=2500):
    stats = Counter()
    huge = 1 << 2048
    for jobs, quantum in (
        ([Job((0,)), Job((4, 5))], 3),
        ([Job((0, 0, 0)), Job((0, 0, 0))], 1),
        ([Job((1, 4), 2, setup=1), Job((1, 9))], 1),
        ([Job((huge + 1, 7), huge), Job((huge, 9), huge)], 1),
        ([Job((1, 1), huge), Job((1, 1), huge + 1)], 1),
        ([Job((1, 1, 1), setup=70, cleanup=500), Job((0, 2, 3), cleanup=200)], 2),
        ([Job((3, 1, 9, 0), cleanup=6), Job((77,))], huge),
    ):
        for limit in (None, 0, 1, 2, 3, 4, 5, 6):
            exercise(jobs, quantum, limit, stats)

    rng = Random(75191)
    for n in range(rounds):
        limit = (None, 0, 1, rng.randint(2, 90), rng.randint(1, 18))[n % 5]
        jobs = []
        for _ in range(rng.randint(1, 7)):
            costs = tuple(rng.choice((0, 1, 10, 99, rng.getrandbits(90)))
                          for _ in range(rng.randint(1, 20)))
            jobs.append(Job(costs, weight=rng.choice((1, 2, 3, 17, huge + rng.randrange(4))),
                            setup=rng.choice((0, 1, 6000)), cleanup=rng.randrange(40),
                            repeat=limit is not None and rng.randrange(3) == 0))
        exercise(jobs, rng.choice((1, 2, 3, 5, 9, 31)), limit, stats)
    print(f"PASS {stats['finished']:,} finished, {stats['interrupted']:,} interrupted, "
          f"{stats['turns']:,} turns, {stats['bounds']:,} prefix inequalities")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    verify(150 if parser.parse_args().quick else 2500)
