"""Route previews for four independent loops on a model railway."""

from operator import itemgetter
from random import Random


_LOOPS = 4
_BLOCKS = 24
_STATIONS = (0, 1, 6, 7, 12, 13, 18, 19)


def label():
    return "Model railway journey previews"


def _setting(rng, block):
    # Straight running between junctions. One junction every three positions.
    if rng.randrange(48) == 0:
        return 0
    seconds = rng.randint(7, 32)
    if block // 2 % 3 == 2 and rng.randrange(2):
        return -seconds
    return seconds


def _stream(rng, adverse):
    count = _LOOPS * _BLOCKS
    initial = tuple((f"exit_{b}", _setting(rng, b)) for b in range(count))
    frames = []
    # Passenger timetable reviews interleaved with short freight planning runs.
    quiet = (0,) * 7
    schedule = quiet + (1, 1) + quiet + (2, 2) + quiet + (3, 3) + quiet
    for loop in schedule:
        requests = []
        if adverse:
            # Whole-exhibit commissioning. Test distinct journeys on all loops.
            edits = rng.sample(range(count), rng.randint(20, 36))
            pairs = rng.sample(range(count * (_BLOCKS - 1)), rng.randint(120, 184))
            for pair in pairs:
                start, end = divmod(pair, _BLOCKS - 1)
                if end >= start % _BLOCKS:
                    end += 1
                requests.append(start * _BLOCKS + end)
        elif loop:
            base = loop * _BLOCKS
            edits = rng.sample(range(base, base + _BLOCKS), rng.randint(4, 9))
            for _ in range(rng.randint(224, 360)):
                start, end = rng.sample(range(_BLOCKS), 2)
                requests.append((base + start) * _BLOCKS + end)
        else:
            # Occasional plan revisions also arrive for idle freight loops.
            pool = count if rng.randrange(3) == 0 else _BLOCKS
            edits = rng.sample(range(pool), rng.choice((0, 0, 0, 1, 1, 2)))
            for _ in range(rng.randint(80, 124)):
                start, end = rng.sample(_STATIONS, 2)
                requests.append(start * _BLOCKS + end)
        changes = tuple((f"exit_{b}", _setting(rng, b)) for b in edits)
        frames.append((changes, tuple(requests)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}


def score(item, read):
    """Seconds to first arrival, or -1 if held or trapped on a cycle."""
    source, target = divmod(item, _BLOCKS)
    at = source % _BLOCKS
    base = source - at
    elapsed = 0
    seen = 0
    while at != target:
        bit = 1 << at
        if seen & bit:
            return -1
        seen |= bit
        setting = read(f"exit_{base + at}")
        if setting == 0:
            return -1
        elapsed += abs(setting)
        at = (at + 2) % _BLOCKS
        if setting < 0:
            at ^= 1
    return elapsed


def post(value):
    """Number of 15-second timetable slots required. Preserve unavailability."""
    return -1 if value < 0 else (value + 14) // 15


def special(payload):
    """Expand a source once to fill every destination on its current path."""
    initial, frames = payload
    settings = dict(initial)
    costs = [[0] * _BLOCKS for _ in range(_LOOPS)]
    links = [[0] * _BLOCKS for _ in range(_LOOPS)]
    paths = [[0] * _BLOCKS for _ in range(_LOOPS)]
    bits = tuple(1 << b for b in range(_BLOCKS))
    blank = [None] * _BLOCKS
    table = blank * (_LOOPS * _BLOCKS)

    def install(loop, at, value):
        costs[loop][at] = abs(value)
        # A hold becomes a self-loop. The traversal stops on its next test.
        links[loop][at] = (((at + 2) % _BLOCKS) ^ (value < 0)) if value else at

    for name, value in initial:
        loop, at = divmod(int(name[5:]), _BLOCKS)
        install(loop, at, value)

    def expand(source):
        loop, at = divmod(source, _BLOCKS)
        cost, link = costs[loop], links[loop]
        row = [-1] * _BLOCKS
        elapsed = mask = 0
        while row[at] == -1:
            row[at] = (elapsed + 14) // 15
            mask |= bits[at]
            elapsed += cost[at]
            at = link[at]
        paths[loop][source % _BLOCKS] = mask
        offset = source * _BLOCKS
        table[offset:offset + _BLOCKS] = row

    answers = []
    for changes, items in frames:
        if changes:
            dirty = [0] * _LOOPS
            for name, value in changes:
                if settings[name] == value:
                    continue
                settings[name] = value
                loop, at = divmod(int(name[5:]), _BLOCKS)
                install(loop, at, value)
                dirty[loop] |= bits[at]
            for loop, changed in enumerate(dirty):
                if changed:
                    masks = paths[loop]
                    for start, visited in enumerate(masks):
                        if visited & changed:
                            offset = (loop * _BLOCKS + start) * _BLOCKS
                            table[offset:offset + _BLOCKS] = blank
                            masks[start] = 0

        # Multiple positions are guaranteed. Gather directly on a warm frame.
        gather = itemgetter(*items)
        reply = gather(table)
        if None in reply:
            for item in items:
                if table[item] is None:
                    expand(item // _BLOCKS)
            reply = gather(table)
        answers.append(reply)
    return tuple(answers)
