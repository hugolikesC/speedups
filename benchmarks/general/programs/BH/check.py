"""Independent full replay, input checks and adversarial edit histories."""

from random import Random

import trial


def legal(value, depth=0):
    if type(value) is tuple:
        return depth < 12 and all(legal(item, depth + 1) for item in value)
    if type(value) is str:
        return value.isascii()
    if type(value) is int:
        return value.bit_length() <= 256
    return value is None or type(value) in (bytes, bool)


def calculate(kind, i, values, data):
    if kind == "stock":
        opening, arrivals, demand = data
        levels = values[0] if values else opening
        out = []
        for n, a, b in zip(levels, arrivals, demand):
            remaining = n + a - b
            if i % 7 in (5, 6):
                remaining -= b
            out.append(remaining if remaining > 0 else 0)
        return tuple(out)
    if kind == "tiles":
        ink, opacity = data
        if not values:
            return ink
        upper = values[1] if len(values) == 2 else ink
        return bytes(low + (high - low) * opacity // 256
                     for low, high in zip(values[0], upper))
    if kind == "sections":
        if not values:
            return f"Revision {1+i} / {data}"
        if len(values) == 2:
            return values[0] + "\n" + data + values[1].split("\n", 1)[0]
        stripped = map(str.strip, values[0].splitlines())
        return "\n".join(data + s for s in stripped if s)
    assert kind == "poses"
    if not values:
        return data
    turns = ((1, 0), (0, 1), (-1, 0), (0, -1))
    parent = values[0]
    rotation = turns.index(parent[:2])
    x, y = data[2:]
    for _ in range(rotation):
        x, y = -y, x
    return turns[(rotation + turns.index(data[:2])) % 4] + (parent[2] + x, parent[3] + y)


def reference(payload):
    kind, initial, edits = payload
    program = ()
    answers = []
    for at, drop, added in edits:
        assert 0 <= at <= at + drop <= len(program)
        program = program[:at] + added + program[at + drop:]
        state = initial
        for i, stage in enumerate(program):
            writes = {}
            for d, src, data in stage:
                writes[d] = calculate(kind, i, tuple(state[j] for j in src), data)
            state = tuple(writes.get(j, value) for j, value in enumerate(state))
        answers.append(state)
    return tuple(answers)


def verify(payload):
    before = repr(payload)
    expected = reference(payload)
    assert legal(payload) and legal(expected)
    assert max(len(before), len(repr(expected))) < 2**20
    for evaluate in (trial.direct, trial.strong, trial.optimized):
        actual = evaluate(payload)
        assert actual == expected and legal(actual), (evaluate.__name__, payload[0])
        assert evaluate((payload[0], payload[1], ())) == ()
        assert actual == expected and repr(payload) == before
    return expected


def stress(payload, seed):
    kind, initial, edits = payload
    pool = edits[0][2]
    rng = Random(seed)

    def pick(limit):
        return int(limit * rng.random())

    n = 0
    history = []
    for _ in range(48):
        at = pick(n + 1)
        drop = pick(n - at + 1)
        new = []
        for _ in range(pick(5)):
            stage = pool[pick(len(pool))]
            mode = pick(4)
            if mode == 0:
                stage = ()
            elif mode == 1:
                stage = stage + pool[pick(len(pool))] + stage[:1]
            new.append(stage)
        history.append((at, drop, tuple(new)))
        n += len(new) - drop
    verify((kind, initial, tuple(history)))


def edges():
    # The first boundary initially needs only slot zero. Dropping the next
    # stage exposes a formerly uncomputed value at the very same boundary.
    first = ((0, (), (b"A", 256)), (1, (), (b"B", 256)))
    last = ((1, (), (b"C", 256)),)
    swap = ((0, (1, 1), (b"", 128)), (1, (0, 0), (b"", 128)))
    history = ((0, 0, (first, last)), (1, 1, ()), (1, 0, (swap,)),
               (1, 1, (swap + last,)), (0, 2, ()))
    assert verify(("tiles", (b"x", b"y"), history)) == (
        (b"A", b"C"), (b"A", b"B"), (b"B", b"A"), (b"B", b"C"), (b"x", b"y"))

    # Inserting an empty stage shifts the surviving revision number.
    draft = ((0, (), "Start"),)
    edits = ((0, 0, (draft,)), (0, 0, ((),)), (0, 1, ()))
    assert verify(("sections", ("",), edits)) == (
        ("Revision 1 / Start",), ("Revision 2 / Start",), ("Revision 1 / Start",))

    # Translation and rotation do not commute. Equal occurrences both count.
    identity = (1, 0, 0, 0)
    turn = ((0, (0,), (0, 1, 0, 0)),)
    shift = ((0, (0,), (1, 0, 2, 0)),)
    edits = ((0, 0, (turn, shift)), (0, 2, (shift, turn)), (0, 0, (shift,)))
    assert verify(("poses", (identity,), edits)) == (
        ((0, 1, 0, 2),), ((0, 1, 2, 0),), ((0, 1, 4, 0),))
    reset = ((0, (), identity),)
    verify(("poses", (identity,), ((0, 0, (turn,) * 9 + (reset,) + (shift,) * 8),
                                    (1, 2, ()), (14, 1, (turn,)), (0, 16, ()))))
    verify(("tiles", (), ((0, 0, ((),)), (0, 1, ()))))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    edges()
    first = trial.cases(1)
    second = trial.cases(2)
    for seed, cases in ((1, first), (2, second)):
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for name, payload in cases.items():
            assert first[name] != second[name]
            verify(payload)
            stress(payload, seed)
    print("All four jobs, both seeds, splice stress and edge cases passed.")


if __name__ == "__main__":
    main()
