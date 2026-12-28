"""Fit ordered rehearsal blocks into proposed theatre bookings."""

from random import Random


# A clear stage, B a table setting, C a staircase. Rows are departure sets.
_SETS = b"ABC"
_MOVE = ((0, 60, 90), (40, 0, 75), (70, 85, 0))


def label():
    return "Theatre rehearsal bookings after scene edits"


def _action(rng, preset):
    layouts = [preset] + rng.choices(range(len(_SETS)), k=rng.randint(10, 12))
    return b"".join(_SETS[i:i + 1] * rng.randint(240, 285) for i in layouts)


def _stream(rng, turnover):
    names = tuple(f"Block {i}" for i in range(1, 17))
    presets = {name: rng.randrange(len(_SETS)) for name in names}
    blocks = tuple((name, start, _action(rng, start)) for name, start in presets.items())
    plans = tuple(
        (rng.randrange(60, 211, 30) * 60, tuple(rng.sample(names, rng.randint(3, 5))))
        for _ in range(40)
    )

    lengths = {name: len(body) for name, _, body in blocks}
    focus = rng.sample(names, 3)
    frames = [()]  # Review the proposed bookings before the first revision.
    for _ in range(15):
        edits = []
        for name in (rng.sample(names, 3) if turnover else (rng.choice(focus),)):
            if turnover:
                begin, end = 0, lengths[name]
                insert = _action(rng, presets[name])
            else:
                remove, add = rng.choice(((0, 30), (45, 0), (60, 60), (60, 45), (30, 60)))
                begin = rng.randint(0, lengths[name] - remove)
                end = begin + remove
                insert = bytes((rng.choice(_SETS),)) * add
            edits.append((name, begin, end, insert))
            lengths[name] += len(insert) - (end - begin)
        frames.append(tuple(edits))
    return (blocks, plans), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _fit(plan, read):
    remaining, order = plan
    stage = 0
    for count, name in enumerate(order):
        preset, final, elapsed = read(name)
        left = remaining - _MOVE[stage][preset] - elapsed
        if left < _MOVE[final][0]:
            return count, remaining - _MOVE[stage][0]
        remaining, stage = left, final
    return len(order), remaining - _MOVE[stage][0]


def direct(payload):
    (blocks, plans), frames = payload
    # A pair of different letters cannot overlap another copy of itself.
    moves = tuple((bytes((a, b)), _MOVE[i][j])
                  for i, a in enumerate(_SETS) for j, b in enumerate(_SETS) if i != j)

    def measure(preset, body):
        sequence = _SETS[preset:preset + 1] + body
        elapsed = len(body) + sum(sequence.count(pair) * cost for pair, cost in moves)
        return preset, _SETS.index(sequence[-1]), elapsed

    bodies = {name: body for name, _, body in blocks}
    fields = {name: measure(preset, body) for name, preset, body in blocks}
    read = fields.__getitem__
    answers = []
    for edits in frames:
        for name, begin, end, insert in edits:
            old = bodies[name]
            body = bodies[name] = old[:begin] + insert + old[end:]
            fields[name] = measure(fields[name][0], body)
        answers.append(tuple(_fit(plan, read) for plan in plans))
    return tuple(answers)


def integrated(engine, payload):
    (blocks, plans), frames = payload
    row = bytearray(256)
    for state, symbol in enumerate(_SETS):
        row[symbol] = state
    table = (bytes(row),) * len(_SETS)
    weights = tuple(tuple(1 + costs[state] for state in row) for costs in _MOVE)

    scans = {}
    fields = {}
    for name, preset, body in blocks:
        scan = scans[name] = engine.scan(table, weights, start=preset)
        fields[name] = (preset, *scan.apply(body))
    bookings = engine.watch(_fit, fields)
    answers = []
    for edits in frames:
        changes = {}
        for name, begin, end, insert in edits:
            result = scans[name].edit(begin, end, insert)
            changes[name] = (fields[name][0], *result)
        answers.append(bookings.apply(plans, changes))
    return tuple(answers)
