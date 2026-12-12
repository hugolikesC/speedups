"""A provisional football table during the last round of a pool tournament."""

from functools import partial
import json
from operator import add
from random import Random


_POOLS = "ABCDEFGHIJKLMNOP"


def _points(previous, goals, against):
    return previous + (3 if goals > against else 1 if goals == against else 0)


def _difference(previous, goals, against):
    return previous + goals - against


def _score(left, right):
    return f"{left}–{right}"


def _overtaken(p1, d1, g1, p2, d2, g2):
    # The earlier team keeps precedence on an exact tie.
    return int((p1, d1, g1) < (p2, d2, g2))


def _rank(team, *changes):
    # Each earlier opponent overtaken improves the starting place by one.
    # Each later opponent getting ahead worsens it by one.
    return team + 1 - sum(changes[:team]) + sum(changes[team:])


def _opening(draw):
    initial = []
    goals = (0, 0, 0, 1, 1, 1, 2, 2, 3, 4)
    for _ in _POOLS:
        records = [[0, 0, 0] for _ in range(4)]
        for i, j in ((0, 2), (1, 3), (0, 3), (1, 2)):
            left, right = goals[draw(len(goals))], goals[draw(len(goals))]
            for team, a, b in ((i, left, right), (j, right, left)):
                record = records[team]
                record[0] = _points(record[0], a, b)
                record[1] += a - b
                record[2] += a
        for record in records:
            initial.extend(record)
        initial.extend((0, 0, 0, 0))
    return tuple(initial)


def _updates(draw):
    # A minute can have several goals, or none. A review may cancel a goal.
    events = [[] for _ in range(90)]
    for _ in range(88):
        slot = 16 * draw(len(_POOLS)) + 12 + draw(4)
        events[draw(90)].append((slot, 1))
    for _ in range(3):
        slot = 16 * draw(len(_POOLS)) + 12 + draw(4)
        minute = draw(88)
        events[minute].append((slot, 1))
        events[minute + 2].append((slot, -1))

    frames = [{}]
    live = {}
    for minute in events:
        edits = {}
        for slot, delta in minute:
            live[slot] = live.get(slot, 0) + delta
            edits[slot] = live[slot]
        frames.append(edits)
    return frames


def case(seed: int):
    """Build the input records, topological graph, named targets and feed."""
    draw = Random(seed).randrange
    initial = _opening(draw)
    nodes, targets, names = [], [], []

    def node(fn, *parents):
        index = len(initial) + len(nodes)
        nodes.append((fn, parents))
        return index

    for group, pool in enumerate(_POOLS):
        base = 16 * group
        live = base + 12
        for side in (0, 2):
            targets.append(node(_score, live + side, live + side + 1))
            names.append(f"{pool}{side + 1}–{pool}{side + 2} score")

        stats = []
        for team in range(4):
            prior = base + 3 * team
            own, other = live + team, live + (team ^ 1)
            stats.append((node(_points, prior, own, other),
                          node(_difference, prior + 1, own, other),
                          node(add, prior + 2, own)))

        # Share each comparison between the two teams it affects.
        changes = [[] for _ in range(4)]
        for i in range(4):
            for j in range(i + 1, 4):
                bit = node(_overtaken, *stats[i], *stats[j])
                changes[i].append(bit)
                changes[j].append(bit)
        for team in range(4):
            rank = node(partial(_rank, team), *changes[team])
            targets.extend((stats[team][0], rank))
            names.extend((f"{pool}{team + 1} points", f"{pool}{team + 1} rank"))
    return initial, tuple(nodes), tuple(targets), tuple(names), _updates(draw)


class _LiveTable:
    """Rebuild every pool on each poll, sorting its four current records once."""

    def __init__(self, initial, names):
        self.pools = [list(initial[i:i + 16]) for i in range(0, len(initial), 16)]
        self.layout = sorted((name, i) for i, name in enumerate(names))
        # A fresh list of pairs of scalar values cannot contain a cycle.
        self.encode = json.JSONEncoder(
            ensure_ascii=True, separators=(",", ":"), allow_nan=False, check_circular=False
        ).encode

    def apply(self, edits):
        for slot, value in edits.items():
            self.pools[slot // 16][slot % 16] = value

        fields = []
        for pool in self.pools:
            p1, d1, g1, p2, d2, g2, p3, d3, g3, p4, d4, g4, a, b, c, d = pool
            u, v = (3, 0) if a > b else (0, 3) if b > a else (1, 1)
            w, z = (3, 0) if c > d else (0, 3) if d > c else (1, 1)
            records = ((p1 + u, d1 + a - b, g1 + a),
                       (p2 + v, d2 + b - a, g2 + b),
                       (p3 + w, d3 + c - d, g3 + c),
                       (p4 + z, d4 + d - c, g4 + d))
            order = sorted(range(4), key=records.__getitem__, reverse=True)
            places = [0] * 4
            for place, team in enumerate(order, 1):
                places[team] = place
            fields.extend((f"{a}–{b}", f"{c}–{d}",
                           records[0][0], places[0], records[1][0], places[1],
                           records[2][0], places[2], records[3][0], places[3]))

        rows = [(name, fields[i]) for name, i in self.layout]
        return (self.encode(rows) + "\n").encode("ascii")


def direct(initial, names):
    return _LiveTable(initial, names)
