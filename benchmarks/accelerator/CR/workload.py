"""Rank busy checkpoint minutes on a running event's timing dashboard."""

from random import Random


_MINUTES = 128
_DELAYS = tuple("delay_%02d" % i for i in range(12))
_WAVES = tuple(("start_%d" % i, "entries_%d" % i) for i in range(8))
_WEIGHTS = (1, 2, 4, 2, 1)


def label():
    return "Running event checkpoint scan forecast"


def k():
    return 12


def score(item, read):
    """Expected scans in tenths at one checkpoint in one event minute."""
    gate, minute = divmod(item, _MINUTES)
    relative = minute - read(_DELAYS[gate])
    if relative < 0:
        return 0
    total = 0
    for start, entries in _WAVES:
        age = relative - read(start)
        if 0 <= age < len(_WEIGHTS):
            total += _WEIGHTS[age] * read(entries)
    return total


def post(value):
    """Display expected scans to the nearest whole scan, half up."""
    return (value + 5) // 10


def _plan(pick):
    plan = []
    elapsed = 0
    for delay in _DELAYS:
        elapsed += 5 + pick(3)
        plan.append((delay, elapsed))
    release = pick(3)
    for start, entries in _WAVES:
        plan.append((start, release))
        plan.append((entries, 130 + pick(271)))
        release += 3 + pick(3)
    return tuple(plan)


def _window(first_gate, gates, first_minute, minutes):
    return tuple(gate * _MINUTES + minute
                 for minute in range(first_minute, first_minute + minutes)
                 for gate in range(first_gate, first_gate + gates))


def _monitor(pick):
    initial = _plan(pick)
    original = dict(initial)
    live = dict(initial)
    panels = tuple(_window(3 * sector, 3, 18 * sector + pick(3), 56)
                   for sector in range(4))
    frames = []
    for turn in range(9):
        update_panel = pick(4)
        comparison_panel = pick(4) if turn % 2 == 0 else -1
        for sector, panel in enumerate(panels):
            changes = []
            if turn and sector == update_panel:
                # Revise one estimated travel time, or restore its nominal value.
                field = _DELAYS[pick(len(_DELAYS))]
                new = original[field]
                if new == live[field]:
                    new += 1 if pick(2) else -1
                changes.append((field, new))
                if turn in (3, 6):
                    # A small group moves to the following start wave.
                    wave = pick(len(_WAVES) - 1)
                    amount = 1 + pick(12)
                    old = _WAVES[wave][1]
                    nxt = _WAVES[wave + 1][1]
                    changes.extend(((old, live[old] - amount), (nxt, live[nxt] + amount)))
                live.update(changes)

            items = panel
            if sector == comparison_panel:
                # The comparison pane repeats one visible minute and adds
                # neighboring checkpoint requests as separate screen positions.
                selected = panel[pick(len(panel))]
                minute = selected % _MINUTES
                items += (selected,) + _window(pick(10), 3, minute, 1)
            frames.append((tuple(changes), items))
    return initial, tuple(frames)


def _scenarios(pick):
    initial = _plan(pick)
    prior = dict(initial)
    frames = []
    for step in range(36):
        # An event planner previews alternative wave plans while moving a
        # short time window across the entire course.
        plan = _plan(pick) if step else initial
        changes = tuple((key, value) for key, value in plan if prior[key] != value)
        prior.update(changes)
        window = _window(0, 12, 3 * step + pick(3), 10 + pick(9))
        frames.append((changes, window))
    return initial, tuple(frames)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {"ordinary": _monitor(pick), "adverse": _scenarios(pick)}


def _profile(fields):
    # All checkpoints see translations of the same wave arrivals. Keep the
    # overflow for late waves out of the displayed horizon, and pad the left
    # with zeros for minutes before any runner can reach a checkpoint.
    bins = [0] * (_MINUTES + len(_WEIGHTS) - 1)
    latest = 0
    for start, entries in _WAVES:
        first = fields[start]
        count = fields[entries]
        if first > latest:
            latest = first
        for age, weight in enumerate(_WEIGHTS):
            bins[first + age] += weight * count
    # The last wave has no effect after five minutes, and post(0) is zero.
    stop = min(_MINUTES, latest + len(_WEIGHTS))
    return (0,) * _MINUTES + tuple(map(post, bins[:stop])) + (0,) * (_MINUTES - stop)


def special(payload):
    """Update the shared forecast and rank each distinct displayed vector."""
    initial, frames = payload
    fields = dict(initial)
    profile = None
    grid = [0] * (len(_DELAYS) * _MINUTES)
    lookup = grid.__getitem__
    winners = {}
    answers = []
    limit = k()
    for changes, items in frames:
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                if name not in _DELAYS:
                    profile = None
        if profile is None:
            profile = _profile(fields)
            delays = [-1] * len(_DELAYS)
        for gate, name in enumerate(_DELAYS):
            delay = fields[name]
            if delay != delays[gate]:
                left = gate * _MINUTES
                offset = _MINUTES - delay
                grid[left:left + _MINUTES] = profile[offset:offset + _MINUTES]
                delays[gate] = delay

        values = tuple(map(lookup, items))
        answer = winners.get(values)
        if answer is None:
            order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
            answer = tuple(order[:limit])
            winners[values] = answer
        answers.append(answer)
    return tuple(answers)
