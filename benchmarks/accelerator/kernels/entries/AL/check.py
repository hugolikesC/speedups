"""Bounded differential checks for the online stream processor."""

from random import Random

import kernel


HUGE = 2**183 + 19


def plain(x):
    return x * 3 - 17


def offset(x, read):
    if x == 0:
        return 7
    field = "blue" if read("gate") else "red"
    return x + read(field) + read(field)


def routed(x, read):
    if x % 7 == 0:
        return x
    route = (x + read("route")) % 3
    field = ("north", "south", "west")[route]
    value = read(field)
    if (value + x) % 2:
        value += read("upper") if read("mode") else read("lower")
    return value + read(field) - x


def exact(result, want):
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == want, (result, want)


class Check:
    def __init__(self, score, post, initial, k, capacity):
        self.fields = None if initial is None else initial.copy()
        self.score = score
        self.post = post
        self.k = k
        self.cap = capacity
        self.engine = kernel.make(score, post, initial, k, capacity)
        assert initial == self.fields
        self.saved = []

    def apply(self, items, changes):
        old_items = tuple(list(items))
        old_changes = changes.copy()
        if self.fields is None:
            mapped = tuple(self.post(self.score(x)) for x in items)
        else:
            self.fields.update(changes)
            mapped = tuple(self.post(self.score(x, self.fields.__getitem__)) for x in items)
        if self.k is None:
            want = mapped
        else:
            order = sorted(range(len(items)), key=lambda i: (-mapped[i], i))
            want = tuple(order[:self.k])
        result = self.engine.apply(items, changes)
        assert items == old_items and changes == old_changes
        exact(result, want)
        self.saved.append((result, want))

        # White-box checks of the retention limits and both dependency indexes.
        engine = self.engine
        memo = engine.memo
        assert len(memo) <= self.cap and len(memo.final) <= self.cap
        assert not memo.trace and memo.fields == self.fields
        for key, names in memo.paths.items():
            assert key in memo and names and len(set(names)) == len(names)
            assert all(key in memo.users.get(f, ()) for f in names)
        for name, users in memo.users.items():
            assert users and all(name in memo.paths[key] for key in users)
        if engine.keys is not None:
            assert len(engine.values) <= len(engine.keys) <= self.cap
            assert all(key in memo for key in engine.keys)
        if engine.last is not None:
            assert len(engine.last) <= len(engine.keys) <= self.cap
        return result

    def finish(self):
        for result, want in self.saved:
            exact(result, want)


def hand():
    env = {"gate": 0, "red": 2, "blue": 7, "spare": 0}
    values = Check(offset, lambda x: x // 4, env, None, 8)
    ranks = Check(offset, lambda x: x // 4, env, 3, 8)
    env["red"] = 99  # Neither engine should depend on the caller's live dict.
    items = (1, 9, 1, 0, -1)
    for change, reply, leaders in (
        ({}, (1, 3, 1, 1, 0), (1, 0, 2)),
        ({"blue": 4, "spare": HUGE}, (1, 3, 1, 1, 0), (1, 0, 2)),
        ({"gate": 1, "blue": 1}, (0, 2, 0, 1, 0), (1, 3, 0)),
        ({"red": 4, "blue": 1}, (0, 2, 0, 1, 0), (1, 3, 0)),
        ({"gate": 0}, (2, 4, 2, 1, 1), (1, 0, 2)),
    ):
        exact(values.apply(items, change), reply)
        exact(ranks.apply(items, change), leaders)
        branch = "blue" if values.fields["gate"] else "red"
        assert set(values.engine.memo.users) == {"gate", branch}
    values.finish()
    ranks.finish()

    repeated = (4, 2, 4, 1, 3) * 5 + (4, 2, 4)
    rank = Check(int, int, None, 13, 5)
    exact(rank.apply(repeated, {}), (0, 2, 5, 7, 10, 12, 15, 17, 20, 22, 25, 27, 4))
    assert rank.engine.keys == repeated[:5] and rank.engine.last is None
    rank.finish()

    # Switching branches with equal replies must still replace dependencies.
    switch = Check(offset, int, {"gate": 0, "red": 3, "blue": 3}, 6, 64)
    switch.apply(repeated, {})
    switch.apply(repeated, {"gate": 1})
    assert set(switch.engine.memo.users) == {"blue", "gate"}
    switch.apply(repeated, {"blue": 5})
    switch.apply(repeated, {"red": 9})
    switch.finish()


def structured():
    for width in range(1, 6):
        for bits in range(1 << width):
            unit = tuple((bits >> i) & 1 for i in range(width))
            word = (unit * 21)[:21]
            case = Check(int, int, None, 21, width)
            case.apply(word, {})
            case.apply(word + unit, {})
            case.finish()

    base = tuple(range(-40, 24))
    periodic = base * 4 + base[:13]
    for k in (None, 3, 32):
        case = Check(plain, lambda x: x // 5, None, k, 128)
        for data in (base, base[:36], base, base + (HUGE,), periodic,
                     periodic[:-2] + (HUGE, periodic[-1]), periodic,
                     (HUGE,) * 211, tuple(range(220)), base[::-1]):
            case.apply(data, {})
        case.finish()

    # The projected values repeat despite distinct source keys.
    for k in (1, 11, 193):
        case = Check(int, lambda x: x % 5, None, k, 1)
        case.apply(tuple(range(193)), {})
        case.apply(tuple(range(-193, 0)), {})
        case.finish()

    case = Check(lambda x, read: -x, int, {}, None, 1)
    case.apply((), {})
    case.apply((HUGE, -HUGE, 0), {})
    case.apply((), {})
    case.finish()


def random_checks(seed):
    rng = Random(seed)
    for cap in (0, 1, 9, 128):
        for watched in (False, True):
            for k in (None, 1, 7):
                fields = dict.fromkeys(("route", "north", "south", "west",
                                        "mode", "upper", "lower", "idle"), 0)
                fields.update(upper=HUGE, lower=-HUGE)
                case = Check(routed if watched else plain, lambda x: x // 3,
                             fields if watched else None, k, cap)
                previous = (1, 0, -2, HUGE, 0, -HUGE, 0)
                for frame in range(16):
                    n = rng.randrange(k or 0, 73)
                    if frame in (2, 3, 4, 11):
                        data = previous
                    elif frame in (5, 12):
                        data = previous[::-1]
                    elif frame in (0, 9) and k is None:
                        data = ()
                    elif frame in (1, 6, 10, 13):
                        width = rng.randrange(1, 10)
                        pattern = tuple(rng.randrange(-6, 7) for _ in range(width))
                        data = (pattern * (1 + n // width))[:n]
                    else:
                        pool = (-HUGE, HUGE, 0, 0, 1, -3, 4, 9, 21)
                        data = tuple(rng.choice(pool) if rng.randrange(3)
                                     else rng.randrange(-50, 51) for _ in range(n))
                    changes = {}
                    if watched:
                        if frame in (2, 11):
                            changes = {"idle": frame, "north": case.fields["north"]}
                        elif frame in (3, 9):
                            changes = {"route": frame + seed, "mode": 1}
                        elif frame in (5, 10, 15):
                            changes = {field: rng.randrange(-12, 12) for field in fields}
                        elif frame % 2 == 0:
                            changes = {"south": -HUGE + frame}
                    case.apply(data, changes)
                    previous = data
                case.finish()


if __name__ == "__main__":
    hand()
    structured()
    random_checks(1)
    random_checks(2)
