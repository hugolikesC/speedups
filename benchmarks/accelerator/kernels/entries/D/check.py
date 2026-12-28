"""Bounded comparisons with a new direct evaluation of every frame."""

from random import Random
import kernel


def plain(x):
    return 3 * (x // 2) - x % 5


def watched(x, read):
    if x % 7 == 0:
        return -x
    name = "a" if (x + read("switch")) & 1 else "b"
    amount = read(name)
    if (amount + x) % 3:
        return x + amount + read(name)
    return (x - read("base")) * read("scale") + amount


def post(raw):
    return raw // 7 if raw % 5 else -(raw // 3)


def identity(x):
    return x


class Trial:
    def __init__(self, score, transform, initial, k, cap):
        self.score, self.post, self.k, self.cap = score, transform, k, cap
        self.fields = None if initial is None else initial.copy()
        self.engine = kernel.make(score, transform, initial, k, cap)
        assert initial == self.fields
        self.saved = []
        self.total = 0

    def send(self, items, changes):
        assert self.k is None or 1 <= self.k <= len(items)
        original = tuple(list(items)), changes.copy()
        if self.fields is None:
            values = tuple(self.post(self.score(x)) for x in items)
        else:
            self.fields.update(changes)
            read = self.fields.__getitem__
            values = tuple(self.post(self.score(x, read)) for x in items)
        expected = values
        if self.k is not None:
            expected = tuple(sorted(range(len(items)),
                                    key=lambda i: (-values[i], i))[:self.k])
        reply = self.engine.apply(items, changes)
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == expected, (self.k, self.cap, len(self.saved), reply, expected)
        assert (items, changes) == original
        self.saved.append((reply, expected, items, changes, original))
        self.total += len(items)
        self.bounds()
        return reply

    def bounds(self):
        e = self.engine
        assert e.fields == self.fields
        assert len(e.live) <= self.cap and len(e.posted) <= self.cap
        if e.last is not None:
            items, reply, active = e.last
            assert len(reply) <= len(items) <= self.cap
            assert all(x in e.live for x in items)
            assert active is None or set(active) == set(items)
        if e.prefix is not None and e.prefix.values is not None:
            p = e.prefix
            assert len(p.values) <= self.cap
            expected = sorted((-v, i) for i, v in enumerate(p.values))
            actual = p.pairs
            if actual is None:
                actual = [(-p.values[i], i) for i in p.leading]
            assert self.k <= len(actual) <= min(self.cap, self.k + 8)
            assert actual == expected[:len(actual)]
        for key, names in e.reads.items():
            assert key in e.live and all(key in e.users[f] for f in names)
        for name, users in e.users.items():
            assert all(name in e.reads[x] for x in users)

    def finish(self):
        for got, want, items, changes, original in self.saved:
            assert got == want and (items, changes) == original
        return self.total


def hand():
    def choose(x, read):
        if x == 0:
            return -10
        if x < 0:
            return read("base") + x
        f = "a" if read("switch") else "b"
        return x + read(f) + read(f)

    initial = dict(switch=0, a=2, b=2, base=7)
    a = Trial(choose, lambda x: x // 2, initial, None, 8)
    b = Trial(choose, lambda x: x // 2, initial, 3, 8)
    initial["base"] = -300  # The two instances must own private copies.
    row = (1, -1, 0, 1, 3)
    for t, first, second in ((a, (2, 3, -5, 2, 3), (10, 3, -5, 10, 11)),
                             (b, (1, 4, 0), (4, 0, 3))):
        assert t.send(row, {}) == first
        # The branch changes but the output initially stays the same.
        assert t.send(row, {"switch": 1}) == first
        assert t.send(row, {"b": 99}) == first
        assert t.send(row, {"a": 10}) == second
        t.send(row, {"a": 10, "switch": 1})
        t.send(row, {"a": 2, "b": -2, "switch": 0})
    c = Trial(lambda x, read: x, identity, {}, None, 1 << 100)
    c.send((), {})
    c.send((3, -4, 3), {})
    return a.finish() + b.finish() + c.finish()


def mixed():
    rng = Random(1)
    pool = tuple(range(-14, 19)) + (1 << 260, -(1 << 301), 1 << 129)
    total = 0
    for track in (False, True):
        for k in (None, 1, 7, 21):
            for cap in (0, 1, 11, 43, 80):
                fields = dict(a=2, b=3, switch=0, base=-7, scale=4) if track else None
                trial = Trial(watched if track else plain, post, fields, k, cap)
                current = []
                for j in range(22):
                    if not current or j % 4 == 0:
                        current = rng.choices(pool, k=rng.randint(k or 0, 56))
                    elif j % 4 == 1:
                        rng.shuffle(current)
                    elif j % 4 == 2:
                        current[rng.randrange(len(current))] = rng.choice(pool)
                    delta = {}
                    if track:
                        names = tuple(fields)
                        if j % 5 == 1:
                            f = rng.choice(names)
                            delta[f] = trial.fields[f]
                        elif j % 5 in (2, 3):
                            delta[rng.choice(names)] = rng.choice(pool)
                        elif j % 5 == 4:
                            delta = {f: rng.choice(pool) for f in names}
                    trial.send(tuple(current), delta)
                if k is None:
                    trial.send((), {"switch": 8} if track else {})
                    trial.send(tuple(current), {})
                total += trial.finish()
    return total


def sparse():
    t = Trial(identity, identity, None, 8, 256)
    row = list(range(240))
    t.send(tuple(row), {})
    for j in range(9):
        # Lose the leading position nine times, exhausting the reserve.
        row[239 - j] = -1 - j
        t.send(tuple(row), {})
        prefix = t.engine.prefix
        if j < 8:
            assert len(prefix.pairs) == 15 - j
        else:
            assert prefix.pairs is None and len(prefix.leading) == 16
    row[0] = 223  # Earlier position at the exact winning score.
    assert t.send(tuple(row), {})[-1] == 0
    row[1] = -1 << 204
    t.send(tuple(row), {})
    row.extend((1 << 300, 223, 223))
    t.send(tuple(row), {})
    del row[-3:]
    t.send(tuple(row), {})
    row.reverse()
    t.send(tuple(row), {})
    t.send(tuple(-x for x in row), {})

    full = Trial(identity, identity, None, 28, 45)
    for length in (28, 29, 31, 28, 30, 28):
        full.send(tuple(range(length)), {})
    return t.finish() + full.finish()


def deferred():
    # Two losing keys change in the background. One becomes a winner only
    # when an unrelated winner drops below the old reserve.
    def score(x, read):
        return x if x >= 0 else read(("a", "b", "high")[-x - 1])

    t = Trial(score, identity, dict(a=10, b=20, high=200), 6, 256)
    row = (-1, -2, -3) + tuple(range(196)) + (-1, -1)
    before = t.send(row, {})
    assert t.send(row, {"a": 190}) == before
    assert t.send(row, {"b": 189}) == before
    assert t.engine.prefix.values[:2] == (10, 20)
    assert (t.engine.live[-1], t.engine.live[-2]) == (190, 189)
    assert t.send(row, {"high": -500})[-1] == 0
    assert t.send(row, {"b": 191})[-2] == 1
    t.send(row[::-1], {})
    t.send(row[::-1], {"high": -900})
    t.send(row[::-1], {"high": 1 << 200})
    return t.finish()


def tied_edits():
    rng = Random(2)
    total = 0
    for k in (3, 91):
        trial = Trial(identity, identity, None, k, 160)
        row = rng.choices(range(-6, 7), k=128)
        for _ in range(30):
            for i in rng.sample(range(len(row)), rng.randrange(1, 7)):
                row[i] = rng.randrange(-6, 7)
            trial.send(tuple(row), {})
        total += trial.finish()
    # A narrow heap selection with ties at both the winner and reserve cuts.
    heap = Trial(identity, identity, None, 3, 512)
    row = [0] * 480
    assert heap.send(tuple(row), {}) == (0, 1, 2)
    row[0], row[-1] = -1, 1
    assert heap.send(tuple(row), {}) == (479, 1, 2)
    row[0], row[-1] = 0, 0
    assert heap.send(tuple(row), {}) == (0, 1, 2)
    return total + heap.finish()


def alternating():
    rng = Random(2)
    total = 0
    for track in (False, True):
        for k in (None, 9):
            fields = dict(a=3, b=5, switch=1, base=9, scale=-2) if track else None
            t = Trial(watched if track else plain, post, fields, k, 64)
            small = tuple(range(-18, 18))
            for j in range(4):
                t.send(small, {})
                if j % 2 == 0:
                    big = tuple(rng.sample(range(50000), 1024))
                else:
                    big = tuple(rng.choices(range(15), k=1024))
                t.send(big, {"switch": j} if track else {})
                t.send(small, {})
            total += t.finish()

    # Only three occurrences exceed the cutoff. The tied winners come
    # from different keys in interleaved order. All ties are also tested.
    for cap in (0, 1, 12):
        t = Trial(identity, lambda x: x // 10, None, 11, cap)
        row = (60, 71, 61, 80) + (61, -42, 60, 62) * 128 + (72,)
        t.send(row, {})
        t.send(row[::-1], {})
        t.send((9, 2, 6) * 130, {})
        total += t.finish()
    return total


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    total = hand() + mixed() + sparse() + deferred() + tied_edits() + alternating()
    assert total < 80000, total
    return total


if __name__ == "__main__":
    main()
