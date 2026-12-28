"""Small differential streams and checks of the retained representations."""

from random import Random

import kernel


def _raw(x):
    return x // 3 if x % 5 else -x


def _watch(x, read):
    if x % 7 == 0:
        return x
    switch = ("east", "west", "north")[x % 3]
    if (read(switch) + x) % 2:
        return read("gain") * x + read(switch) + read("bias")
    return x // 2 - read("shift") + read("shift") // 3


def _bucket(x):
    return x // 4


def _identity(x):
    return x


class _Trial:
    def __init__(self, score, post, initial, k, cap):
        self.score, self.post = score, post
        self.fields = None if initial is None else initial.copy()
        self.k, self.cap = k, cap
        self.engine = kernel.make(score, post, initial, k, cap)
        assert initial == self.fields
        self.given = initial
        self.saved = []
        self.size = 0

    def frame(self, items, changes):
        self.size += len(items)
        before = tuple(list(items)), changes.copy()
        start = None if self.given is None else self.given.copy()
        if self.fields is None:
            scores = tuple(self.post(self.score(x)) for x in items)
        else:
            self.fields.update(changes)
            scores = tuple(self.post(self.score(x, self.fields.__getitem__)) for x in items)
        if self.k is None:
            expected = scores
        else:
            order = sorted(range(len(items)), key=lambda i: (-scores[i], i))
            expected = tuple(order[:self.k])

        got = self.engine.apply(items, changes)
        assert (items, changes) == before and self.given == start
        assert type(got) is tuple and all(type(i) is int for i in got)
        assert got == expected, (items, changes, got, expected)
        self.saved.append((got, expected, changes, before[1]))

        # Check capacity, reverse links and the exact prefix, independently
        # of the public reply. This also checks nonwinning keys after edits.
        engine = self.engine
        memo = engine.values
        assert memo.fields == self.fields
        assert len(memo) <= self.cap and len(memo.posts) <= self.cap
        assert set(memo.deps) <= set(memo)
        links = {(key, name) for key, fields in memo.deps.items() for name in fields}
        assert links == {(key, name) for name, keys in memo.users.items() for key in keys}
        if engine.items is None:
            assert not engine.positions and engine.vector is None and engine.reply is None
            assert engine.head is None
        else:
            assert self.cap and engine.items == items and len(items) <= self.cap
            assert engine.reply == got and set(items) <= set(memo)
            assert tuple(memo.get(key) for key in items) == scores
            sites = {}
            for i, x in enumerate(items):
                sites.setdefault(x, []).append(i)
            if engine.complete:
                assert engine.positions == sites
            for x, positions in engine.positions.items():
                assert positions == sites[x][:len(positions)]
                if not engine.complete:
                    assert positions == sites[x][:engine.width]
            if self.k is not None:
                assert self.k <= len(engine.head) <= engine.width
                prefix = order[:len(engine.head)]
                assert engine.head == set(prefix)
                assert engine.cut == (-scores[prefix[-1]], prefix[-1])
            else:
                assert tuple(engine.vector) == scores
        return got

    def finish(self):
        for got, expected, changes, saved in self.saved:
            assert got == expected and changes == saved
        return self.size


def _hand():
    def choose(x, read):
        return x if x % 2 == 0 else x + read("b" if read("mode") else "a")

    config = {"mode": 0, "a": 0, "b": 7}
    full = _Trial(choose, lambda x: x // 2, config, None, 8)
    rank = _Trial(choose, lambda x: x // 2, config, 3, 8)
    config["mode"] = 1  # Neither engine may borrow the caller's dictionary.
    seq = (5, 4, 5, 6, 1)
    for change in ({}, {"mode": 1, "b": -1}, {"a": 96}):
        assert full.frame(seq, change) == (2, 2, 2, 3, 0)
        assert rank.frame(seq, change) == (3, 0, 1)
    assert full.frame(seq, {"b": 4}) == (4, 2, 4, 3, 2)
    assert rank.frame(seq, {"b": 4}) == (0, 2, 3)
    assert full.frame((), {"b": 4}) == ()
    assert full.frame((), {}) == ()
    assert full.frame((1,), {}) == (2,)
    return full.finish() + rank.finish()


def _random(seed, watched, k, cap):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    big = 10**73
    params = {"gain": 2, "bias": -3, "shift": 5, "east": 1, "west": 0, "north": -1}
    trial = _Trial(_watch if watched else _raw, _bucket, params if watched else None, k, cap)
    keys = (-big, big, 0, 0, 2, -2, 9, 9, 9, 3, -1, 7, -11, 42, 1, 4)

    def item():
        return keys[pick(len(keys))] if pick(4) else pick(101) - 50

    lower = k or 0
    for _ in range(2):
        for step in range(18):
            if step < 4:
                length = (lower if step == 0 else
                          max(1, lower) if step == 1 else
                          lower + pick(33 - lower) if step == 2 else 28)
                items = tuple(item() for _ in range(length))
            elif step < 12:
                data = list(items)
                if step == 6:
                    data.append(item())
                elif step == 8:
                    data.pop()
                elif step == 10:
                    data[1], data[-1] = data[-1], data[1]
                else:
                    for _ in range(1 + pick(2)):
                        data[pick(len(data))] = item()
                items = tuple(data)
            elif step == 13:
                items = tuple(list(items))

            changes = {}
            if watched:
                if step in (0, 3, 11):
                    changes = {field: item() for field in params}
                elif step in (5, 7, 9, 12, 14):
                    changes[tuple(params)[pick(len(params))]] = item()
                elif step in (4, 16):
                    changes = trial.fields.copy()
                elif step == 8:
                    changes = {"west": big + 1, "gain": -big}
            trial.frame(items, changes)
    return trial.finish()


def _fanout(k):
    def function(x, read):
        return x + read("local") if not x else x * read("common")

    trial = _Trial(function, _identity, {"common": 1, "local": 2}, k, 256)
    seq = (0,) * 140 + tuple(range(1, 15)) * 3
    trial.frame(seq, {})
    trial.frame(seq, {"local": 80})
    trial.frame(seq, {"local": -5})
    trial.frame(seq, {"common": -3})  # promote the inverse index
    data = list(seq)
    for i in (0, 1, 127, 128, 139, 140, 177, 181):
        data[i] = (i + 4) % 7
        trial.frame(tuple(data), {"local": 20 - i})
    trial.frame(tuple(data) + (1, 0, 0), {"common": 2})
    trial.frame(tuple(data[:-1]), {"local": 101})
    trial.frame(tuple(data[:-1]), {"local": 101})
    return trial.finish()


def _turnover(k):
    trial = _Trial(_identity, _identity, None, k, 132)
    seq = list(range(132))
    trial.frame(tuple(seq), {})
    for i in range(32):
        seq[-i - 1] = -200 - i  # remove successive leaders
        trial.frame(tuple(seq), {})
    seq[0], seq[127], seq[128], seq[131] = 700, 701, 701, 700
    trial.frame(tuple(seq), {})
    trial.frame(tuple(seq[:128]), {})
    trial.frame(tuple(seq) + (702,), {})  # cannot retain this ordered frame
    trial.frame(tuple(seq), {})
    return trial.finish()


def main():
    used = _hand()
    for seed in (1, 2):
        for watched in (False, True):
            for k in (None, 1, 9):
                for cap in (0, 1, 17, 64):
                    used += _random(seed, watched, k, cap)
    for k in (None, 7):
        used += _fanout(k)
        used += _turnover(k)
    for k in (None, 4):
        trial = _Trial(lambda x, read: -x, _bucket, {}, k, 4)
        for seq in ((1, 2, 3, 4), (7, 2, 3, 4), (4, 3, 3, 1), (1, 1, 1, 1)):
            trial.frame(seq, {})
        used += trial.finish()
    assert used < 80000


if __name__ == "__main__":
    main()
