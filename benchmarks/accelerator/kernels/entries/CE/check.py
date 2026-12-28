"""Small exact differential checks and checks of the two cache invariants."""

from random import Random

import kernel


def direct(score, post, fields, items, k):
    if fields is None:
        values = [post(score(x)) for x in items]
    else:
        values = [post(score(x, fields.__getitem__)) for x in items]
    if k is None:
        return tuple(values)
    order = sorted(range(len(items)), key=lambda i: (-values[i], i))
    return tuple(order[:k])


class Case:
    def __init__(self, score, post, initial, k, capacity):
        self.score, self.post, self.k = score, post, k
        self.fields = None if initial is None else initial.copy()
        self.run = kernel.make(score, post, initial, k, capacity)
        assert self.fields == initial
        self.initial = initial
        self.kept = []

    def step(self, items, changes):
        before = changes.copy()
        original = tuple(list(items))
        if self.fields is not None:
            self.fields.update(changes)
        expected = direct(self.score, self.post, self.fields, items, self.k)
        answer = self.run.apply(items, changes)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected, (items, changes, answer, expected)
        self.kept.append((answer, expected, items, original, changes, before))
        self.check_indexes()
        return answer

    def check_indexes(self):
        for bank in (self.run.sources, self.run.posts):
            assert len(bank.data) <= bank.limit
            assert bank.recent | bank.previous <= bank.data.keys()
        for raw, value in self.run.posts.data.items():
            assert value == self.post(raw)
        watch = self.run.watch
        if watch is not None:
            assert watch.fields == self.fields
            assert watch.fields is not self.initial
            assert watch.pending.keys().isdisjoint(watch.linked)
            assert watch.pending.keys() | watch.linked.keys() == self.run.sources.data.keys()
            assert watch.dirty <= watch.linked.keys()
            reverse = {}
            for key, names in watch.linked.items():
                for name in names:
                    reverse.setdefault(name, set()).add(key)
                if key not in watch.dirty:
                    assert self.run.sources.data[key] == self.post(
                        self.score(key, self.fields.__getitem__)
                    )
            assert reverse == watch.users

    def finish(self):
        for answer, expected, items, original, changes, before in self.kept:
            assert answer == expected and items == original and changes == before
        return sum(len(record[2]) for record in self.kept)


def pick(x, read):
    if x == 0:
        return 7
    side = "a" if read("gate") else "b"
    return x + read(side) + read(side)


def hand_checks():
    initial = dict(gate=1, a=2, b=5)
    case = Case(pick, lambda x: x, initial, None, 4)
    initial["a"] = 400
    frame = (3, 0, 3, -1)
    assert case.step(frame, {}) == (7, 7, 7, 3)
    assert case.step(frame, {"a": 2}) == (7, 7, 7, 3)
    assert not case.run.watch.linked
    assert case.step((), {"b": -8}) == ()
    assert case.step(frame, {}) == (7, 7, 7, 3)
    assert set(case.run.watch.users) == {"gate", "a"}
    assert case.step((0,), {"gate": 0}) == (7,)
    assert case.run.watch.dirty == {3, -1}
    assert case.step(frame, {}) == (-13, 7, -13, -17)
    assert set(case.run.watch.users) == {"gate", "b"}
    assert case.step((3,), {"a": -100, "b": 1}) == (5,)
    assert initial == dict(gate=1, a=400, b=5)
    ranked = Case(pick, lambda x: -abs(x), dict(gate=1, a=2, b=5), 3, 1)
    assert ranked.step(frame, {}) == (3, 0, 1)
    assert ranked.step((3, 0, 3), {"gate": 0}) == (1, 0, 2)
    tied = Case(lambda x: x, lambda raw: 0, None, 2, 0)
    assert tied.step((7, 6, 5, 5, 1) * 5, {}) == (0, 1)
    return case.finish() + ranked.finish() + tied.finish()


def sweeps():
    hot = (3, -7)
    case = Case(pick, lambda x: x * x, dict(gate=1, a=3, b=0), 1, 8)
    case.step(hot, {})
    case.step(hot[::-1], {"b": -1})
    for i in range(32):
        scan = tuple(range(100 + i * 32, 132 + i * 32))
        if i < 20 and i % 4 == 3:
            scan = scan[:19] + hot + scan[19:]
        case.step(scan, {"b": i})
        if i < 20:
            assert set(hot) <= case.run.watch.users["a"]
            assert case.run.watch.dirty.isdisjoint(hot)
    assert set(hot).isdisjoint(case.run.sources.data)
    # Repeated post inputs can survive even when every source is different.
    post_case = Case(lambda x: x // 100, lambda y: -y, None, None, 4)
    post_case.step((1, 2), {})
    post_case.step((3, 4), {})
    for i in range(5):
        post_case.step(tuple(100 * j for j in range(10 + 20 * i, 30 + 20 * i)), {})
        assert 0 in post_case.run.posts.data
    return case.finish() + post_case.finish()


def branching(x, read):
    if x % 5 == 0:
        return x % 13
    selector = read("mode") + x
    field = "left" if selector & 1 else "right"
    if read(field) < x:
        return read(field) * x + read("add")
    return selector + read("mode") - read(field)


def transform(raw):
    return raw * raw - (raw % 11) - (1 << 108)


def randomized():
    total = 0
    big = 1 << 211
    variants = (
        (lambda x: x * x if x & 1 else x % 7, None),
        (lambda x, read: x % 4, {}),
        (branching, dict(mode=3, left=-1, right=100, add=big)),
    )
    for seed in (17, 41):
        rng = Random(seed)
        pool = [-big, big, -2, -1, 0, 1, 2, 3, 4, 5, 7, 10, big - 1]
        for score, initial in variants:
            for capacity in (0, 1, 2, 7, 17, big):
                for k in (None, 1, 2, 6):
                    case = Case(score, transform, initial, k, capacity)
                    for t in range(22):
                        n = (k or 0) if t % 8 == 3 else rng.randint(k or 0, 22)
                        keys = rng.choices(pool, k=n)
                        if t % 3 == 0:
                            for j in range(n // 2):
                                keys[j] = 1000 * t + j + 100
                        rng.shuffle(keys)
                        changes = {}
                        if initial:
                            name = rng.choice(tuple(initial))
                            if t % 5 == 1:
                                changes[name] = case.fields[name]
                            elif t % 5 == 2:
                                changes = {f: rng.choice(pool) for f in initial}
                            elif t % 5 in (3, 4):
                                changes[name] = rng.choice(pool)
                        case.step(tuple(keys), changes)
                    total += case.finish()
    return total


if __name__ == "__main__":
    count = hand_checks() + sweeps() + randomized()
    assert 0 < count < 80000
