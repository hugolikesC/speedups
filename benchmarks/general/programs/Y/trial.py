"""Ordered notifications for live channels driven by common progress."""

from bisect import bisect_right, insort
from itertools import accumulate
from math import isqrt
from random import Random


# Each rule starts in state zero. The next boundary is strictly in the future.
def _frame(ends, age):
    return bisect_right(ends, age % ends[-1])


def _frame_due(ends, age, frame):
    return age - age % ends[-1] + ends[frame]


def _display(ends, age, old, frame):
    return frame


def _level(scale, age):
    return (isqrt(1 + 8 * (age // scale)) - 1) // 2


def _level_due(scale, age, level):
    return scale * (level + 1) * (level + 2) // 2


def _rewards(scale, age, old, level):
    return tuple(range(old + 1, level + 1))


def _lots(rule, age):
    usage, stock, pack = rule
    return max(0, (usage * age - stock + pack - 1) // pack)


def _lot_due(rule, age, lots):
    usage, stock, pack = rule
    return (stock + pack * lots) // usage + 1


def _purchase(rule, age, old, lots):
    usage, stock, pack = rule
    return (lots - old) * pack, stock + lots * pack - age * usage


def _operators(kind):
    if kind == "frames":
        return _frame, _frame_due, _display
    if kind == "levels":
        return _level, _level_due, _rewards
    if kind == "parts":
        return _lots, _lot_due, _purchase
    raise ValueError(kind)


def _compile(kind, raw):
    return tuple(accumulate(raw)) if kind == "frames" else raw


def direct(payload):
    """Evaluate each active channel at every sample."""
    kind, initial, rows = payload
    value, _, change = _operators(kind)
    live = [[key, _compile(kind, raw), 0, 0] for key, raw in initial]
    events = []
    now = 0
    for row, (advance, edit) in enumerate(rows):
        now += advance
        if advance:
            for slot in live:
                key, rule, origin, old = slot
                age = now - origin
                state = value(rule, age)
                if state != old:
                    events.append((row, key, change(rule, age, old, state)))
                    slot[3] = state
        if edit:
            pos, key, raw = edit
            live[pos] = [key, _compile(kind, raw), now, 0]
    return tuple(events), tuple((k, now - t, s) for k, _, t, s in live)


def strong(payload):
    """Keep per-channel boundaries and skip rows before the minimum."""
    kind, initial, rows = payload
    ops = _operators(kind)
    boundary = ops[1]
    live = [[k, _compile(kind, raw), 0, 0] for k, raw in initial]
    due = [boundary(rule, 0, 0) for _, rule, _, _ in live]
    return _sweep(kind, ops, enumerate(rows), live, due, 0, [])


def _sweep(kind, ops, steps, live, due, now, events):
    value, boundary, change = ops
    wake = min(due) if due else None
    for row, (advance, edit) in steps:
        now += advance
        if wake is not None and now >= wake:
            for pos, at in enumerate(due):
                if at <= now:
                    key, rule, start, old = live[pos]
                    age = now - start
                    state = value(rule, age)
                    if state != old:
                        events.append((row, key, change(rule, age, old, state)))
                        live[pos][3] = state
                    due[pos] = start + boundary(rule, age, state)
            wake = min(due)
        if edit:
            pos, key, raw = edit
            rule = _compile(kind, raw)
            live[pos] = [key, rule, now, 0]
            due[pos] = now + boundary(rule, 0, 0)
            # A replaced minimum may cause one unnecessary scan.
            if due[pos] < wake:
                wake = due[pos]
    return tuple(events), tuple((k, now - t, s) for k, _, t, s in live)


class _Group:
    __slots__ = "start", "raw", "rule", "due", "state", "positions", "row", "notice"

    def __init__(self, start, raw, kind, boundary):
        self.start = start
        self.raw = raw
        self.rule = _compile(kind, raw)
        self.due = start + boundary(self.rule, 0, 0)
        self.state = 0
        self.positions = []
        self.row = -1
        self.notice = None


def optimized(payload):
    """Share exact trajectories. Scatter their changes in physical slot order."""
    kind, initial, rows = payload
    # Sparse sharing at enrollment rarely warrants maintaining membership.
    if len(initial) < 4 or 2 * len({raw for _, raw in initial}) > len(initial):
        return strong(payload)
    ops = _operators(kind)
    value, boundary, change = ops
    groups = {}
    keys = []
    owners = []
    for pos, (key, raw) in enumerate(initial):
        group = groups.get((0, raw))
        if group is None:
            group = _Group(0, raw, kind, boundary)
            groups[0, raw] = group
        group.positions.append(pos)
        keys.append(key)
        owners.append(group)

    wake = min(g.due for g in groups.values())
    events = []
    now = 0
    steps = enumerate(rows)
    for row, (advance, edit) in steps:
        now += advance
        if now >= wake:
            fired = 0
            wake = None
            for group in groups.values():
                if group.due <= now:
                    age = now - group.start
                    rule = group.rule
                    state = value(rule, age)
                    if state != group.state:
                        group.notice = change(rule, age, group.state, state)
                        group.state = state
                        group.row = row
                        only = group
                        fired += 1
                    group.due = group.start + boundary(rule, age, state)
                if wake is None or group.due < wake:
                    wake = group.due
            if fired == 1:
                for pos in only.positions:
                    events.append((row, keys[pos], only.notice))
            elif fired:
                for key, g in zip(keys, owners):
                    if g.row == row:
                        events.append((row, key, g.notice))
        if edit:
            pos, key, raw = edit
            old = owners[pos]
            old.positions.remove(pos)
            if not old.positions:
                del groups[old.start, old.raw]
            group = groups.get((now, raw))
            if group is None:
                group = _Group(now, raw, kind, boundary)
                groups[now, raw] = group
            insort(group.positions, pos)
            owners[pos] = group
            keys[pos] = key
            if 2 * len(groups) > len(keys):
                # Continue from the current state without replaying any row.
                live = [[k, g.rule, g.start, g.state] for k, g in zip(keys, owners)]
                due = [g.due for g in owners]
                return _sweep(kind, ops, steps, live, due, now, events)
            if group.due < wake:
                wake = group.due
    final = tuple((k, now - g.start, g.state) for k, g in zip(keys, owners))
    return tuple(events), final


def label():
    return (
        "Report changed animation frames on a display wall",
        "Award every level reached by players in a cooperative game",
        "Order full packs of parts for a sequence of production batches",
        "Handle frequent player replacements during a busy match",
    )


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def roster(count, rules):
        base = 10**9 + pick(10**8)
        return tuple((base + i * 103, rules[pick(len(rules))]) for i in range(count))

    # Reused animation clips with variable frame holds and irregular samples.
    clips = tuple(tuple(21 + pick(40) for _ in range(5 + pick(8))) for _ in range(4))
    wall = roster(48, clips)
    samples = []
    for i in range(108):
        swap = (pick(48), 3000000 + i, clips[pick(4)]) if i in (51, 86) else None
        samples.append((5 + pick(17), swap))

    # Award batches include occasional large bonuses and late arrivals.
    scales = (1 + pick(3), 4 + pick(5), 9 + pick(5), 14 + pick(8))
    players = roster(40, scales)
    encounters = []
    for i in range(96):
        newcomer = (pick(40), 4000000 + i, scales[pick(4)]) if i in (29, 62) else None
        prize = pick(45) + (120 + pick(300) if i % 17 == 0 else 0)
        encounters.append((prize, newcomer))

    # Parts with common consumption and carton sizes, then two substitutions.
    supplies = tuple((rate, 10 + pick(pack), pack)
                     for rate, pack in ((1, 40), (2, 100), (4, 200), (6, 250)))
    bins = roster(48, supplies)
    orders = []
    for i in range(112):
        substitute = (pick(48), 5000000 + i, supplies[pick(4)]) if i in (54, 55) else None
        orders.append((1 + pick(26), substitute))

    # A shared roster gradually disperses into unrelated trajectories.
    rotating = roster(24, scales[:2])
    changes = tuple((1 + pick(60), (i % 24, 6000000 + i, 1 + pick(60)))
                    for i in range(96))
    return {
        "first": ("frames", wall, tuple(samples)),
        "second": ("levels", players, tuple(encounters)),
        "third": ("parts", bins, tuple(orders)),
        "adverse": ("levels", rotating, changes),
    }
