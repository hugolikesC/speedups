"""Bounded, deterministic checks against fresh evaluation in input order."""

from itertools import product
from random import Random

import kernel


BIG = 1 << 149


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def exact(answer, want, label):
    require(type(answer) is tuple and all(type(x) is int for x in answer), (label, "type"))
    require(answer == want, (label, answer, want))


def masks(items):
    groups = {}
    for i, x in enumerate(items):
        groups[x] = groups.get(x, 0) | (1 << i)
    return groups


def storage(engine, capacity, items, result, k):
    values = engine.values
    require(len(values) <= capacity and len(values.post) <= capacity, "cache capacity")
    for key, fields in values.deps.items():
        require(key in values and len(fields) == len(set(fields)), "retired dependency")
        for field in fields:
            require(key in values.users[field], "missing reader")
    for field, keys in values.users.items():
        for key in keys:
            require(field in values.deps[key], "extra reader")
    if engine.items is None:
        require(engine.at is None and engine.groups is None and engine.reply is None
                and engine.pieces is None, "retired frame")
        return
    require(0 < capacity and len(engine.items) <= capacity, "frame capacity")
    require(engine.items == items and engine.at == masks(items), "occurrence index")
    require(values.keys() == engine.at.keys(), "active keys")
    if k is not None:
        require(engine.groups == masks(result), "score groups")
        if engine.levels is not None:
            require(engine.levels == sorted(engine.groups), "score ordering")
        for score, part in engine.pieces.items():
            positions = tuple(i for i, value in enumerate(result) if value == score)
            require(part == positions[:len(part)], "cached tie prefix")
        end = engine.reply[-1]
        require(engine.cut == result[end] and engine.prefix == (2 << end) - 1, "cut")


def replay(score, post, initial, k, cap, frames):
    before = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    engine = kernel.make(score, post, initial, k, cap)
    saved, total = [], 0
    for step, (items, changes) in enumerate(frames):
        pairs = tuple(changes.items())
        if state is None:
            values = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        want = values if k is None else tuple(sorted(
            range(len(items)), key=lambda i: (-values[i], i))[:k])
        got = engine.apply(items, changes)
        label = (step, cap, k, len(items))
        exact(got, want, label)
        storage(engine, cap, items, values, k)
        require(initial == before and tuple(changes.items()) == pairs, (label, "mutation"))
        saved.append((got, want, items, changes, pairs))
        total += len(items)
    for got, want, items, changes, pairs in saved:
        exact(got, want, "retained reply")
        require(tuple(changes.items()) == pairs and type(items) is tuple, "retained inputs")
    return total


def hand():
    def choose(key, read):
        if key == 1:
            return read("right") if read("switch") else read("left")
        return 2 * key + 2

    initial = dict(left=5, right=4, switch=0)
    frames = (
        ((1, 0, 1, 2, 2, 0), {}, (2, 1, 2, 3, 3, 1), (3, 4, 0)),
        ((1, 0, 1, 2, 2, 0), {"switch": 1}, (2, 1, 2, 3, 3, 1), (3, 4, 0)),
        ((1, 0, 1, 2, 2, 0), {"right": 8, "left": -7}, (4, 1, 4, 3, 3, 1), (0, 2, 3)),
        ((2, 1, 2, 1, 0, 2), {"right": 6}, (3, 3, 3, 3, 1, 3), (0, 1, 2)),
    )
    engines = [kernel.make(choose, lambda v: v // 2, initial, k, 6) for k in (None, 3)]
    initial["left"] = 999  # Caller storage must already be detached.
    saved = []
    for items, changes, full, top in frames:
        for engine, want in zip(engines, (full, top)):
            got = engine.apply(items, changes)
            exact(got, want, "hand")
            saved.append((got, want))
    for got, want in saved:
        exact(got, want, "hand retained")
    return len(saved) * 6


def plain(x):
    return x * 17 - 3 if x & 1 else -x * 11


def watched(x, read):
    if x % 11 == 0:
        return -x
    selector = (x + read("mode")) % 5
    lane = "lane" + str(selector)
    rate = read(lane)
    if (rate + x) & 1:
        return x * rate + read("offset") + read(lane)
    return x - rate + read("left" if rate < 0 else "right")


def project(raw):
    return -(raw // 7) if raw % 5 == 0 else (raw % 17) // 4 - 2


def random_frames(seed, k, initial):
    rng = Random(seed)
    small = k or 0
    pool = tuple(range(-9, 10)) + (BIG, -BIG, 0, 1, 1, 2, 2)
    frames = []
    data = list(pool[:18])
    for i in range(30):
        op = i % 10
        if op == 1 and data:
            data[rng.randrange(len(data))] = rng.choice(pool)
        elif op == 2:
            data.insert(len(data) // 2, rng.choice(pool))
        elif op == 3 and len(data) > small:
            data.pop(0)
        elif op == 4:
            rng.shuffle(data)
        elif op == 5:
            data = [rng.choice(pool) for _ in range(rng.randint(small, 28))]
        elif op == 6:
            data = [rng.choice(pool)] * max(small, 9)
        elif op == 7:
            data = [BIG, -BIG, 1, 0, 1, BIG, -BIG, 11, 2, -2, 3]
        elif op == 8:
            data = [1] * small
        elif op == 9:
            data = [rng.choice(pool) for _ in range(18)]
        changes = {}
        if initial is not None:
            if i % 9 == 4:
                changes = {f: rng.choice(pool) for f in initial}
            elif i % 4 == 1:
                changes = {"mode": rng.randrange(-3, 4), "lane0": rng.choice(pool)}
            elif i % 4 == 2:
                changes = {"unused": 1}
            elif i % 4 == 3:
                changes = {rng.choice(tuple(initial)): rng.choice(pool)}
        frames.append((tuple(data), changes))
    return frames


def fanout():
    def lane(key, read):
        return read(str(key))

    fields = {str(i): v for i, v in enumerate((20, 20, 18, 18, 14, 10, 6, 2, 4))}
    a = tuple(range(8)) * 24
    b = (a[7],) + a[1:7] + (a[0],) + a[8:]
    c = b[:81] + (8, 7, 0) + b[81:]
    d = c[:6] + c[23:]
    frames = (
        (a, {}), (a, {"7": 4}), (a, {"7": 21}), (a, {"7": 20}),
        (b, {}), (b, {"8": 70}), (c, {"3": 22}), (d, {"8": -9}),
        (d + (5, 6), {"6": 30}), (d, {"6": 30}),
        (d, dict.fromkeys(fields, -BIG)), (d[::-1], {}), (a, {"0": BIG}),
    )
    return sum(replay(lane, lambda v: v // 2, fields, k, 256, frames)
               for k in (None, 12, 171))


def rankings():
    # Shrink and grow a tie across the cutoff. A below-cutoff edit removes
    # part of an old prefix before that prefix is needed for selection again.
    items = (0,) * 8 + (1,) * 19 + (2,) * 12 + (3,) * 9 + (4,) * 16
    fields = {"0": 20, "1": 10, "2": 10, "3": 1, "4": 0}
    frames = tuple((items, edits) for edits in (
        {}, {"0": 2}, {"0": 21}, {"2": 0}, {"0": 1}, {"2": 10},
        {"3": 14}, {"1": 14}, {"1": 1, "3": 1, "2": 1, "4": 1},
    ))
    total = replay(lambda x, read: read(str(x)), int, fields, 20, 64, frames)
    # Batched level deletion and insertion, including a single shared score.
    items = tuple(range(-36, 36))
    frames = tuple((items, edits) for edits in (
        {}, {"offset": BIG}, {"scale": 0}, {"scale": -1}, {"offset": -BIG},
    ))
    total += replay(lambda x, read: x * read("scale") + read("offset"), int,
                    {"scale": 1, "offset": 0}, 31, 80, frames)
    return total


def small_transitions():
    # All 24 x 24 ordered transitions. The -1 key ties with one of the
    # two fixed scores, so a move can either change or preserve each site.
    def score(x, read):
        return 2 * x + read("offset") if x == -1 else 2 * x

    states = [(items, {"offset": offset}) for n in (1, 2)
              for items in product((-1, -2, 1), repeat=n) for offset in (-1, 4)]
    frames = [state for pair in product(states, repeat=2) for state in pair]
    return sum(replay(score, lambda v: v // 2, {"offset": 4}, k, 3, frames)
               for k in (None, 1))


def main():
    total = hand() + fanout() + rankings() + small_transitions()
    fields = dict(mode=0, offset=3, left=7, right=-5, unused=1,
                  lane0=2, lane1=-3, lane2=4, lane3=0, lane4=BIG)
    for seed in (1, 2):
        for score, initial in ((plain, None), (watched, fields)):
            for k in (None, 1, 5):
                frames = random_frames(seed, k, initial)
                for cap in (0, 1, 9, 64):
                    total += replay(score, project, initial, k, cap, frames)
    total += replay(lambda x, read: -x, project, {}, None, 1,
                    (((), {}), ((BIG,), {}), ((1, 1), {}), ((), {})))
    # Exercise the large-frame fallback once and return to indexed mode.
    total += replay(plain, project, None, 3, 4200,
                    (((1, 2, 1), {}), (tuple(range(7)) * 586, {}), ((4, 4, 3), {})))
    require(total < 80000, "check size")
    return total


if __name__ == "__main__":
    main()
