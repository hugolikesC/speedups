"""Queue missing render passes from successive animation exposure sheets."""

import random
import re


_PASSES = ("background", "mist", "reflections")
_SHOTS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def label():
    return "Queue animation passes after cuts and dissolves"


def inputs(seed):
    rng = random.Random(seed)

    def durations():
        lengths = [rng.randint(120, 360) for _ in _SHOTS]
        # A few flash inserts can be shorter than the preceding dissolve.
        for shot in rng.sample(range(len(lengths)), 5):
            lengths[shot] = rng.randint(6, 18)
        return lengths

    lengths = durations()
    setup = tuple(
        (rng.choice((0, 0, 8, 12, 24)), tuple(
            max(0, length + rng.randint(-60, 30)) for _ in _PASSES
        )) for length in lengths
    )

    def sheet(order, spans):
        return "".join(_SHOTS[s] * spans[s] for s in order).encode("ascii")

    # A locked sequence gets trims and a pair of adjacent takes trades places.
    order = list(range(len(setup)))
    local = [sheet(order, lengths)]
    for edit in range(1, 16):
        i = rng.randrange(len(order) - 1)
        if edit % 5 == 0:
            order[i], order[i + 1] = order[i + 1], order[i]
        else:
            shot = order[i]
            trim = 5 if lengths[shot] < 24 else 32
            lengths[shot] = max(1, lengths[shot] + rng.randint(-trim, trim))
        local.append(sheet(order, lengths))

    # Alternative assemblies draw different subsets of the same takes.
    turnover = []
    for _ in range(16):
        order = rng.sample(range(len(setup)), rng.randint(18, len(setup)))
        turnover.append(sheet(order, durations()))
    return {"local": (setup, tuple(local)), "turnover": (setup, tuple(turnover))}


def _scan(data):
    """One record per contiguous run, including partial runs at both ends."""
    return tuple((m[1][0] - 65, m.end() - m.start())
                 for m in re.finditer(rb"(.)\1*", data, re.DOTALL))


def _merge(left, right):
    if not left or not right or left[-1][0] != right[0][0]:
        return left + right
    shot, length = left[-1]
    joint = (shot, length + right[0][1])
    return left[:-1] + (joint,) + right[1:]


def _queue(rows):
    # Longest remaining pass first, then shot and pass name.
    return tuple(sorted(rows, key=lambda row: (row[2] - row[3], row[0], row[1])))


def direct(payload):
    setup, frames = payload
    replies = []
    for snapshot in frames:
        runs = _scan(snapshot)
        rows = []
        for i, (shot, end) in enumerate(runs):
            limit, rendered = setup[shot]
            if limit and i + 1 < len(runs):
                end += min(limit, runs[i + 1][1])
            for name, done in zip(_PASSES, rendered):
                if end > done:
                    rows.append((_SHOTS[shot], name, done + 1, end))
        replies.append(_queue(rows))
    return tuple(replies)


def integrated(engine, payload):
    setup, frames = payload
    n = len(setup)
    jobs = tuple((shot, name, done) for shot, (_, rendered) in enumerate(setup)
                 for name, done in zip(_PASSES, rendered))

    def fields(runs):
        # Inputs 0..n-1 hold lengths. The second half holds successor IDs.
        lengths = [0] * n
        following = [-1] * n
        previous = -1
        for shot, length in runs:
            lengths[shot] = length
            if previous >= 0:
                following[previous] = shot
            previous = shot
        return tuple(lengths + following)

    def compute(q, read, ask):
        if q < n:
            # All unfinished passes on this shot share its dissolve.
            successor = read(n + q)
            return 0 if successor < 0 else min(setup[q][0], read(successor))
        shot, _, done = jobs[q - n]
        length = read(shot)
        limit = setup[shot][0]
        if not length or length + limit <= done:
            return 0
        end = length + ask(shot) if limit else length
        return end if end > done else 0

    documents = engine.documents(_scan, _merge).then(fields)
    previous = fields(())
    queries = engine.queries(previous, n + len(jobs), compute)
    requests = tuple(range(n, n + len(jobs)))
    replies = []
    for snapshot in frames:
        current = documents.apply(snapshot)
        edits = {i: value for i, value in enumerate(current) if value != previous[i]}
        ends = queries.apply(edits, requests)
        replies.append(_queue(
            (_SHOTS[shot], name, done + 1, end)
            for (shot, name, done), end in zip(jobs, ends) if end
        ))
        previous = current
    return tuple(replies)
