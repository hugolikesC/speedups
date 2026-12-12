"""Alarm board for a storage facility. All measurements are in tenths."""

import json
from functools import partial
from random import Random

_ROOMS = 12
_PROBES = 10
_WIDTH = 4 + 2 * _PROBES  # two inclusive bands, followed by (temperature, RH) pairs


def _temperature(value, low, high):
    if value is None:
        return "T?"
    return "cold" if value < low else "hot" if value > high else ""


def _humidity(value, low, high):
    if value is None:
        return "RH?"
    return "dry" if value < low else "damp" if value > high else ""


def _label(t, h):
    return t + "/" + h if t and h else t or h or None


def _affected(*labels):
    return len(labels) - labels.count(None)


def _missing(*flags):
    return flags.count("T?") + flags.count("RH?")


def _state(affected, missing, *flags):
    if not affected:
        return "clear"
    if missing == 2 * _PROBES:
        return "offline"
    # Two probes must agree on the same excursion to escalate.
    if max(flags.count("hot"), flags.count("cold"),
           flags.count("damp"), flags.count("dry")) >= 2:
        return "alarm"
    return "watch"


def _total(*counts):
    return sum(counts)


def _count(label, *states):
    return states.count(label)


def _history(seed):
    rng = Random(seed)
    rooms = range(_ROOMS)
    door, vent, wall, outage = rng.sample(rooms, 4)
    centers = [(rng.randrange(180, 221), rng.randrange(450, 551)) for _ in rooms]
    offsets = [[(rng.randint(-3, 3), rng.randint(-10, 10)) for _ in range(_PROBES)]
               for _ in rooms]

    def sample(minute):
        edits = {}
        for room, (t0, h0) in enumerate(centers):
            if room == outage and 61 < minute < 70:
                continue  # no further reports until the gateway reconnects
            full = minute % 20 == 0 or (room == outage and minute in (61, 70))
            probes = range(_PROBES) if full else range(minute % 5, _PROBES, 5)
            for p in probes:
                slot = room * _WIDTH + 4 + 2 * p
                dt, dh = offsets[room][p]
                t = t0 + dt + rng.randint(-2, 2)
                h = h0 + dh + rng.randint(-5, 5)
                if room == door and p < 3:
                    t += 5 * max(0, min(minute - 10, 36 - minute, 6))
                    if p == 0 and 18 <= minute < 27:
                        h = None  # loss of RH even while temperature is high
                if room == vent and p < 4:
                    pulse = max(0, min(minute - 78, 108 - minute, 6))
                    t -= 5 * pulse
                    h -= 15 * pulse
                if room == wall and p < 2:
                    h += 40
                if room == outage and minute == 61:
                    t = h = None
                edits[slot], edits[slot + 1] = t, h
        return edits

    baseline = sample(0)
    for room, (t, h) in enumerate(centers):
        for j, limit in enumerate((t - 20, t + 20, h - 60, h + 60)):
            baseline[room * _WIDTH + j] = limit
    frames = [{}]
    for minute in range(1, 121):
        frames.append(sample(minute))
        if minute in (45, 75):
            # A temporary tighter humidity ceiling, applied between samples.
            frames.append({wall * _WIDTH + 3: centers[wall][1] + (20 if minute == 45 else 60)})
    return tuple(baseline[i] for i in range(_ROOMS * _WIDTH)), frames


def case(seed: int):
    """Return input slots, calculations, output indices, field names and edits."""
    initial, frames = _history(seed)
    nodes, targets, names = [], [], []

    def add(fn, parents, name=None):
        index = len(initial) + len(nodes)
        nodes.append((fn, tuple(parents)))
        if name is not None:
            names.append(name)
            targets.append(index)
        return index

    affected, missing, states = [], [], []
    for room in range(_ROOMS):
        prefix = f"room/{room + 1:02d}/"
        base = room * _WIDTH
        flags, labels = [], []
        for p in range(_PROBES):
            slot = base + 4 + 2 * p
            t = add(_temperature, (slot, base, base + 1))
            h = add(_humidity, (slot + 1, base + 2, base + 3))
            flags.extend((t, h))
            labels.append(add(_label, (t, h), prefix + f"probe/{p + 1:02d}"))
        a = add(_affected, labels, prefix + "summary/affected")
        m = add(_missing, flags, prefix + "summary/missing")
        states.append(add(_state, (a, m, *flags), prefix + "summary/state"))
        affected.append(a)
        missing.append(m)
    add(_total, affected, "site/affected-probes")
    add(partial(_count, "alarm"), states, "site/alarm-rooms")
    add(_total, missing, "site/missing-channels")
    add(partial(_count, "offline"), states, "site/offline-rooms")
    add(partial(_count, "watch"), states, "site/watch-rooms")
    return initial, tuple(nodes), tuple(targets), tuple(names), frames


class _Panel:
    def __init__(self, initial, names):
        self.values = list(initial)
        self.names = names
        self.ordered = names == tuple(sorted(names))
        self.encode = json.JSONEncoder(ensure_ascii=True, separators=(",", ":"),
                                       allow_nan=False).encode

    def apply(self, edits) -> bytes:
        x = self.values
        for index, value in edits.items():
            x[index] = value
        out, states = [], []
        affected_total = missing_total = 0
        for base in range(0, len(x), _WIDTH):
            tmin, tmax, hmin, hmax = x[base:base + 4]
            faults = []
            for slot in range(base + 4, base + _WIDTH, 2):
                t, h = x[slot], x[slot + 1]
                if (t is not None and tmin <= t <= tmax and
                        h is not None and hmin <= h <= hmax):
                    out.append(None)
                    continue
                tf = _temperature(t, tmin, tmax)
                hf = _humidity(h, hmin, hmax)
                faults.extend((tf, hf))
                out.append(_label(tf, hf))
            affected = len(faults) // 2
            missing = faults.count("T?") + faults.count("RH?")
            state = _state(affected, missing, *faults)
            out.extend((affected, missing, state))
            affected_total += affected
            missing_total += missing
            states.append(state)
        out.extend((affected_total, states.count("alarm"), missing_total,
                    states.count("offline"), states.count("watch")))
        rows = list(zip(self.names, out))
        if not self.ordered:
            rows.sort()
        return (self.encode(rows) + "\n").encode("ascii")


def direct(initial, names):
    """Build a full-scan panel that retains only raw inputs and fixed configuration."""
    return _Panel(initial, names)
