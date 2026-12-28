"""Small deterministic direct-oracle checks for the online kernel."""

from random import Random

import kernel


BIG = 1 << 190


def identity(x):
    return x


def branch(x, read):
    if x % 7 == 0:
        return x
    field = "left" if (x + read("gate")) % 2 == 0 else "right"
    a = read(field)
    return a + read(field) - x % 11 + (read("extra") if a < 0 else 0)


def plain(x):
    return x if x % 5 == 0 else (x % 13) - 6


def finish(x):
    return -x if x % 3 else 0


class Trial:
    def __init__(self, score, post, initial, k, capacity):
        self.model = kernel.make(score, post, initial, k, capacity)
        self.score = score
        self.post = post
        self.k = k
        self.initial = initial
        self.original = None if initial is None else initial.copy()
        self.fields = None if initial is None else initial.copy()
        self.saved = []
        self.count = 0

    def send(self, items, changes):
        items_before = tuple(list(items))
        changes_before = changes.copy()
        if self.fields is None:
            scores = [self.post(self.score(x)) for x in items]
        else:
            self.fields.update(changes)
            scores = [self.post(self.score(x, self.fields.__getitem__)) for x in items]
        if self.k is None:
            expected = tuple(scores)
        else:
            assert self.k <= len(scores)
            expected = tuple(sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:self.k])
        result = self.model.apply(items, changes)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == expected, (items_before, changes_before, result, expected)
        self.saved.append((result, expected, items, items_before, changes, changes_before))
        self.count += len(items)
        self.check_state()
        return result

    def check_state(self):
        model = self.model
        source = model.source
        assert self.initial == self.original
        assert source.fields == self.fields
        assert len(source) <= model.capacity and len(source.post) <= model.capacity
        for frame in (model.previous, model.ranked, model.answer):
            assert frame is None or len(frame) <= model.capacity
        if model.previous is not None:
            assert set(model.previous) <= source.keys()
        assert source.names.keys() <= source.keys()
        assert {(x, name) for x, names in source.names.items() for name in names} == {
            (x, name) for name, keys in source.users.items() for x in keys
        }
        for answer, values, items, original, changes, before in self.saved:
            assert answer == values and items == original and changes == before


def hand():
    trial = Trial(identity, identity, None, 3, 1)
    assert trial.send((7, 1, 7, -9, 1), {}) == (0, 2, 1)
    assert trial.send((-BIG, 2, BIG, BIG), {}) == (2, 3, 1)
    empty = Trial(lambda x, read: -x, identity, {}, None, 0)
    assert empty.send((), {}) == ()
    assert empty.send((1, 3, 1), {}) == (-1, -3, -1)

    fields = dict(gate=0, left=4, right=9, extra=-2)
    watched = Trial(branch, identity, fields, None, 5)
    keys = (2, 7, 2, 2)
    assert watched.send(keys, {}) == (6, 7, 6, 6)
    assert watched.send(keys, {"left": 4}) == (6, 7, 6, 6)
    assert watched.send((), {"gate": 1}) == ()
    assert watched.send(keys, {"left": 10}) == (16, 7, 16, 16)
    assert watched.send(keys, {"right": -1}) == (-6, 7, -6, -6)
    assert watched.send(keys, {"extra": BIG}) == (BIG - 4, 7, BIG - 4, BIG - 4)
    watched.send((3, 4, 7, 8, 9), {})
    watched.send(keys, dict(gate=0, left=2, right=1, extra=0))

    # Exercise cold admission, a direct pass, a hot pass and a weak sample.
    switch = Trial(identity, identity, None, 5, 24)
    switch.send(tuple(range(12)), {})
    assert switch.model.source.wait == 3
    switch.send(tuple(range(12, 24)), {})
    assert switch.model.previous is None
    switch.send(tuple(reversed(range(12))), {})
    assert switch.model.source.hot
    switch.send(tuple(range(10, 22)), {})
    assert switch.model.previous is not None
    assert switch.model.source.wait == 3
    switch.send(tuple(range(10, 22)), {})
    for test in (trial, empty, watched, switch):
        test.check_state()
    return trial.count + empty.count + watched.count + switch.count


def tiers():
    count = 0
    base = [4] * 64
    frames = [tuple(base)]
    for positions in (
        {1: BIG, 3: BIG, 60: 5},
        {0: -7, 5: -BIG, 6: -7, 63: -3},
        {0: BIG, 1: -BIG, 2: 6, 3: -9, 28: 6, 58: 10, 61: -9, 63: 2},
        {i: i * i for i in range(9, 18)},
        {0: BIG, 32: -BIG, 63: BIG},
        {16: BIG, 32: -BIG, 48: 9},
    ):
        values = base.copy()
        for position, value in positions.items():
            values[position] = value
        frames.append(tuple(values))
    for k in range(1, 65):
        trial = Trial(identity, identity, None, k, (0, 1, 64)[k % 3])
        for frame in frames:
            trial.send(frame, {})
        count += trial.count
    # Changed keys and changed fields can both preserve the final score vector.
    trial = Trial(branch, lambda x: int(x == 7), dict(gate=0, left=4, right=8, extra=-2), 56, 64)
    for pair, update in [((2, 7), {}), ((4, 7), {}), ((4, 7), {"left": 9}),
                         ((4, 7), {"gate": 1, "right": -1}), ((7, 4), {})]:
        trial.send((pair[0],) * 62 + (pair[1],) * 2, update)
    return count + trial.count


def randomized(seed):
    rng = Random(seed)
    fields = dict(gate=0, left=3, right=-1, extra=BIG, unused=-BIG)
    count = 0
    for score, initial in [(plain, None), (branch, fields)]:
        for k in (None, 1, 6, 38):
            for cap in (0, 1, 13, 96):
                trial = Trial(score, finish, initial, k, cap)
                prior = ()
                for step, n in enumerate((60, 60, 60, 48, 52, 48, 64, 40, 48, 64, 56, 48)):
                    if k is None and step in (3, 11):
                        items = ()
                    elif step == 1:
                        items = prior
                    elif step == 2:
                        items = tuple(reversed(prior))
                    elif step in (4, 5, 6, 10):
                        items = tuple(rng.sample(range(-150, 151), n))
                    else:
                        pool = [BIG, -BIG, -1, 0, 7, 8] + [rng.randint(-25, 25) for _ in range(6)]
                        items = tuple(rng.choices(pool, k=n))
                    changes = {}
                    if initial is not None:
                        if step in (1, 7):
                            changes = {"left": trial.fields["left"]}
                        elif step in (2, 9):
                            changes = {"gate": trial.fields["gate"] ^ 1}
                        elif step in (3, 8, 11):
                            changes = {name: rng.choice((BIG, -BIG, -3, 2, 0)) for name in fields}
                        elif step:
                            changes = {rng.choice(tuple(fields)): rng.randint(-9, 9)}
                    trial.send(items, changes)
                    prior = items
                count += trial.count
    return count


if __name__ == "__main__":
    total = hand() + tiers() + randomized(1) + randomized(2)
    assert total == 69_029 and total < 80_000
