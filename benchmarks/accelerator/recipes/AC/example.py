"""Decide whether a rehearsal and the final stage clearance fit a booking."""

from itertools import groupby
from random import Random


# Rows and columns are bare floor, bench, cafe and desk. Units are five seconds.
_TURNS = (
    (0, 6, 9, 12),
    (4, 0, 11, 14),
    (8, 13, 0, 12),
    (10, 15, 13, 0),
)
_LAYOUTS = (b"A", b"B", b"C", b"D")
_FIRST = ord("A")
_NOTE = ord(".")
_TICK = 5


def label():
    return "Theatre rehearsal booking with scene changes"


def _stream(rng, turnover):
    # A nominal three hours of passages and half an hour for notes and turns.
    gaps = (0, 0, 0, 3, 6, 9, 12, 18, 24)
    snapshots = []
    for frame in range(24):
        if turnover or frame == 0:
            if turnover:
                lengths = [12 * rng.randint(6, 9) for _ in range(24)]
            else:
                lengths = [72, 84, 96, 108] * 6
                rng.shuffle(lengths)
            scenes = [(rng.choice(_LAYOUTS), length, rng.choice(gaps))
                      for length in lengths]
            closing = rng.choice(gaps)
        elif frame % 6 == 0:
            closing = rng.choice(gaps)
        else:
            i = rng.randrange(len(scenes))
            layout, length, gap = scenes[i]
            change = rng.randrange(3)
            if change == 0:
                layout = rng.choice(_LAYOUTS)
            elif change == 1:
                length = max(12, length + rng.choice((-18, -6, 6, 18)))
            else:
                gap = rng.choice(gaps)
            scenes[i] = layout, length, gap
        plan = b"".join(b"." * gap + layout * length for layout, length, gap in scenes)
        snapshots.append(plan + b"." * closing)
    return 210 * 60, tuple(snapshots)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _decision(booked, ticks, holds, layout, spare):
    extra = _TICK * holds
    clear = _TICK * max(0, _TURNS[layout][0] - spare)
    total = _TICK * ticks + extra + clear
    return extra, clear, total, total <= booked


def direct(payload):
    """Charge one change per active run, using the preceding notes as credit."""
    booked, snapshots = payload
    replies = []
    for tape in snapshots:
        layout = spare = holds = 0
        for code, run in groupby(tape):
            if code == _NOTE:
                spare = len(list(run))
            else:
                target = code - _FIRST
                holds += max(0, _TURNS[layout][target] - spare)
                layout, spare = target, 0
        replies.append(_decision(booked, len(tape), holds, layout, spare))
    return tuple(replies)


def _program(engine):
    # State encodes the last layout and usable consecutive notes since then.
    width = 1 + max(map(max, _TURNS))
    table, weights = [], []
    for times in _TURNS:
        for spare in range(width):
            row = [0] * 256
            cost = [0] * 256
            row[_NOTE] = len(table) + 1 if spare + 1 < width else len(table)
            for target, required in enumerate(times):
                row[_FIRST + target] = target * width
                cost[_FIRST + target] = max(0, required - spare)
            table.append(bytes(row))
            weights.append(tuple(cost))
    return engine.scan(tuple(table), tuple(weights), start=0), width


def integrated(engine, payload):
    """Apply the exact single splice between consecutive timeline exports."""
    booked, snapshots = payload
    scan, width = _program(engine)
    old = None
    replies = []
    for tape in snapshots:
        if old is None:
            state, holds = scan.apply(tape)
        else:
            begin, end, left, right = engine.bounds(old, tape)
            state, holds = scan.edit(begin, end, tape[left:right])
        layout, spare = divmod(state, width)
        replies.append(_decision(booked, len(tape), holds, layout, spare))
        old = tape
    return tuple(replies)
