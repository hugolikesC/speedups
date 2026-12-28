"""Spectator boards for pace groups on a 20 km running course."""

from operator import itemgetter
from random import Random


_WIDTH = 11  # Start and ten checkpoints, two kilometres apart.


def label():
    return "Running event checkpoint boards"


def score(item, read):
    """Seconds on the race clock at this checkpoint."""
    anchor = item
    stamp = read(f"t{anchor}")
    while stamp == -1:
        anchor -= 1
        stamp = read(f"t{anchor}")
    if anchor == item:
        return stamp
    return stamp + 2 * (item - anchor) * read(f"p{item // _WIDTH}")


def post(value):
    """Display the nearest minute, with half minutes rounded up."""
    return (value + 30) // 60


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    groups = 8
    opening, reports = [], []
    for g in range(groups):
        base = g * _WIDTH
        pace = 225 + 24 * g + pick(11)
        clock = g * 75
        opening.extend(((f"p{g}", pace), (f"t{base}", clock)))
        reports.append((clock + 6 * pace + pick(150), f"p{g}", pace + pick(13) - 6))
        for section in range(1, _WIDTH):
            name = f"t{base + section}"
            opening.append((name, -1))
            clock += 2 * pace + pick(31) - 15
            arrived = clock + pick(50)
            if pick(18) == 0:
                arrived += 900  # A late report can leave a gap before a known split.
            if pick(4) == 0:
                reports.append((arrived, name, clock + pick(25) - 12))
                arrived += 150 + pick(300)
            reports.append((arrived, name, clock))

    initial = tuple(opening)
    reports.sort()
    cycle = [g * _WIDTH + j for j in range(1, _WIDTH) for g in range(groups)]

    def live():
        # Three displays cycle through the checkpoint pages in course order.
        items = cycle * 3
        if pick(5) == 0:
            pos = groups * pick(len(items) // groups)
            start = pick(groups) * _WIDTH
            items[pos:pos] = range(start, start + _WIDTH)
        elif pick(7) == 0:
            pos = groups * pick(len(items) // groups)
            del items[pos:pos + groups]
        return tuple(items)

    def replay():
        # Shot order varies. Some views are requested again for cutaways.
        size = groups * _WIDTH
        shots = sorted(range(size), key=lambda _: draw())
        shots.extend(pick(size) for _ in range(pick(15)))
        return tuple(shots)

    def stream(rewind):
        last = dict(initial)
        frames = []
        for frame in range(40 if rewind else 25):
            now = pick(8641) if rewind else 360 * frame
            current = dict(initial)
            for released, name, value in reports:
                if released > now:
                    break
                current[name] = value
            changes = tuple((name, current[name]) for name, _ in initial
                            if current[name] != last[name])
            frames.append((changes, replay() if rewind else live()))
            last = current
        return initial, tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}


def special(payload):
    """Share exact predictions along each course, then gather the current display."""
    initial, frames = payload
    groups = len(initial) // (_WIDTH + 1)
    step = [0] * groups
    observed = [-1] * (groups * _WIDTH)
    seconds = [-1] * len(observed)
    minutes = [0] * len(observed)
    layout = None
    answers = []

    for changes, items in frames:
        starts = []
        for name, value in initial + changes:
            i = int(name[1:])
            if name[0] == "p":
                if step[i] != 2 * value:
                    step[i] = 2 * value
                    starts.append(i * _WIDTH)
            elif observed[i] != value:
                observed[i] = value
                starts.append(i)
        initial = ()

        # Resolve overlapping changes left to right, after applying the batch.
        covered = 0
        changed = False
        for first in sorted(starts):
            if first < covered:
                continue
            group, offset = divmod(first, _WIDTH)
            stride = step[group]
            for j in range(first, (group + 1) * _WIDTH):
                value = observed[j]
                if value == -1:
                    value = seconds[j - 1] + stride
                if value == seconds[j]:
                    if offset:  # Same input to the next step, and pace did not change.
                        break
                    continue
                seconds[j] = value
                minute = post(value)
                if minute != minutes[j]:
                    minutes[j] = minute
                    changed = True
            covered = j + 1

        if items != layout:
            layout = items
            gather = itemgetter(*items)
            reply = gather(minutes)
        elif changed:
            reply = gather(minutes)
        answers.append(reply)
    return tuple(answers)
