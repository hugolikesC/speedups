"""Black-box comparisons to fresh chronological evaluation."""

from random import Random

import kernel


def require(ok, details):
    if not ok:
        raise AssertionError(details)


class Trial:
    def __init__(self, score, post, initial, k, capacity):
        self.score, self.post, self.k = score, post, k
        self.state = None if initial is None else initial.copy()
        self.engine = kernel.make(score, post, initial, k, capacity)
        require(initial == self.state, "Constructor changed initial fields")
        self.initial = initial
        self.backup = None if initial is None else tuple(initial.items())
        self.saved = []
        self.total = 0

    def apply(self, items, changes):
        expected_items = tuple(list(items))
        expected_changes = tuple(changes.items())
        if self.state is None:
            values = [self.post(self.score(x)) for x in items]
        else:
            self.state.update(changes)
            read = self.state.__getitem__
            values = [self.post(self.score(x, read)) for x in items]
        if self.k is None:
            expected = tuple(values)
        else:
            order = sorted(range(len(values)), key=lambda j: (-values[j], j))
            expected = tuple(order[:self.k])
        actual = self.engine.apply(items, changes)
        require(type(actual) is tuple and all(type(x) is int for x in actual),
                ("Wrong result type", actual))
        require(actual == expected,
                ("Mismatch", self.k, len(self.saved), items, changes, actual, expected))
        self.saved.append((actual, expected, items, expected_items, changes, expected_changes))
        self.total += len(items)
        return actual

    def finish(self):
        if self.initial is not None:
            require(tuple(self.initial.items()) == self.backup, "Initial state mutated")
        for actual, wanted, items, old_items, changes, old_changes in self.saved:
            require(actual == wanted, "Retained reply changed")
            require(items == old_items and tuple(changes.items()) == old_changes,
                    "Frame input mutated")
        return self.total


def _gate(x, read):
    if x == 1:
        field = "left" if read("gate") == 0 else "right"
        return read(field) + read(field)
    if x == 2:
        return read("fixed")
    return 2 * x


def hand():
    # Switching branches leaves the first result unchanged but changes
    # which future field edits are observable.
    items = (1, 0, 2, 1, 3, 4, 2, 5)
    initial = {"gate": 0, "left": 6, "right": 3, "fixed": 12, "spare": 0}
    steps = (
        ({}, (6, 0, 6, 6, 3, 4, 6, 5), (0, 2, 3)),
        ({"gate": 1, "right": 6}, (6, 0, 6, 6, 3, 4, 6, 5), (0, 2, 3)),
        ({"left": 99}, (6, 0, 6, 6, 3, 4, 6, 5), (0, 2, 3)),
        ({"right": 2}, (2, 0, 6, 2, 3, 4, 6, 5), (2, 6, 7)),
        ({"fixed": 11}, (2, 0, 5, 2, 3, 4, 5, 5), (2, 6, 7)),
        ({"fixed": 10}, (2, 0, 5, 2, 3, 4, 5, 5), (2, 6, 7)),
        ({"right": 5}, (5, 0, 5, 5, 3, 4, 5, 5), (0, 2, 3)),
    )
    total = 0
    for capacity in (0, 1, 8, 15):
        plain = Trial(_gate, lambda n: n // 2, initial, None, capacity)
        ranked = Trial(_gate, lambda n: n // 2, initial, 3, capacity)
        for changes, values, indices in steps:
            require(plain.apply(items, changes) == values, "Hand values")
            require(ranked.apply(items, changes) == indices, "Hand positions")
        # Invalidate a previously cached key while it is absent, then restore it.
        for trial in (plain, ranked):
            trial.apply((0, 3, 4, 5, 5, 5, 5, 5), {})
            trial.apply((0, 3, 4, 5, 5, 5, 5, 5), {"right": -20})
            trial.apply(items, {})
            total += trial.finish()

    fields = initial.copy()
    engine = kernel.make(_gate, lambda n: n // 2, fields, None, 1)
    fields["left"] = 1000
    require(engine.apply((1,), {}) == (6,), "Retained caller's dictionary")
    require(engine.apply((), {"gate": 1}) == (), "Empty frame")
    require(engine.apply((1,), {}) == (3,), "Change on empty frame was lost")
    return total + 2


_NAMES = tuple("field" + str(i) for i in range(12))
_BIG = (1 << 186) + 23


def _watched(x, read):
    if x % 9 == 0:
        return x
    name = _NAMES[x % 12]
    base = read(name)
    if (base + x) % 3 == 0:
        return base - x
    other = read(_NAMES[(base - x) % 12])
    if other < 0:
        return other + read(name) + x
    return read(_NAMES[(x + other) % 12]) - other


def _plain(x):
    return x // 3 - (x % 7)


def _empty(x, read):
    return -x


def randomized(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def number():
        return (-_BIG, _BIG, draw(17) - 8, -2, 0, -1, 1)[draw(7)]

    total = 0
    for score, fields in ((_plain, None), (_empty, {}),
                          (_watched, {n: number() for n in _NAMES})):
        for capacity in (0, 1, 5, 17, 40, 1 << 100):
            for k in (None, 1, 5):
                trial = Trial(score, lambda n: n // 5, fields, k, capacity)
                short = k or 0
                items = ()
                for step in range(22):
                    if step == 0 or step in (3, 5, 16, 18, 20):
                        size = short + draw(26 - short)
                        items = tuple(number() if draw(3) else draw(41) - 20
                                      for _ in range(size))
                    elif step in (2, 11, 17):
                        items = items[::-1]
                    elif step == 15:
                        items = (number(),) * short
                    elif step == 19:
                        items = (number(),) * max(1, short)
                    else:
                        items = tuple(list(items))
                    changes = {}
                    if fields:
                        if step < 5:
                            for name in _NAMES:
                                if draw(10):
                                    changes[name] = number()
                        elif 5 <= step <= 10 or step > 16:
                            changes[_NAMES[draw(12)]] = number()
                        elif step == 12:
                            changes.update(trial.state)
                        elif step == 15:
                            changes = {name: number() for name in _NAMES}
                    trial.apply(items, changes)
                total += trial.finish()
    return total


def phases():
    # Four rows per field share a read path. Most inputs stay fixed
    # while the writes change from broad to sparse and then stop.
    def grouped(x, read):
        field = _NAMES[x % 12]
        select = read(field)
        extra = read(_NAMES[(x + 1) % 12]) if select < 0 else read(field)
        return extra + x // 12

    total = 0
    items = tuple(range(48)) + (2, 5, 7, 7, 0, 11)
    for k in (None, 1, 9, len(items)):
        trial = Trial(grouped, lambda n: n % 11, dict.fromkeys(_NAMES, 0), k, 54)
        for step in range(5):
            changes = {name: (i + step) % 8 - 3 for i, name in enumerate(_NAMES)
                       if i != step}
            trial.apply(items, changes)
        for i, name in enumerate(_NAMES):
            trial.apply(items, {name: i + 10})
        for _ in range(4):
            trial.apply(tuple(list(items)), {})
        total += trial.finish()
    return total


def boundary():
    # Many duplicate occurrences. A challenger can tie the old cutoff
    # on either side of the winning position, then drop below it again.
    items = (0, 1, 2, 1, 3, 4, 5, 6, 0, 7, 8, 9, 0, 1, 10, 11) * 3
    initial = dict.fromkeys(_NAMES, 0)
    initial.update(field0=10, field1=9)
    total = 0
    for k in (1, 3, 8):
        trial = Trial(lambda x, read: read(_NAMES[x]), lambda n: n, initial, k, 48)
        trial.apply(items, {})
        tied = trial.apply(items, {"field1": 10})
        dropped = trial.apply(items, {"field1": 9})
        if k == 3:
            require(tied == (0, 1, 3) and dropped == (0, 8, 12), "Tie repair")
        for fields in ({"field1": 11}, {"field7": 11}, {"field6": 12, "field7": 8},
                       {"field1": -2, "field6": -3}, {"field11": 10}, {}):
            trial.apply(items, fields)
        total += trial.finish()
    return total


def main():
    count = hand() + phases() + boundary() + randomized(1) + randomized(2)
    require(count < 80000, "Check budget")
    print("PASS", count, "items including both modes, full and ranked replies,",
          "broad and sparse changes, repeated frames and retained inputs and replies")


if __name__ == "__main__":
    main()
