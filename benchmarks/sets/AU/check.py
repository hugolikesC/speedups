"""Run a second oracle and verify that deliberate faults are detected."""

from audit import Mismatch, exercise


def _score(x):
    return type(x) is int and -10**12 <= x <= 10**12


class Pairs:
    def __init__(self, spec):
        if type(spec) is not tuple or len(spec) != 2:
            raise ValueError("bad spec")
        initial, self.k = spec
        if type(initial) is not tuple or not all(map(_score, initial)):
            raise ValueError("bad initial scores")
        if type(self.k) is not int or not 1 <= self.k <= len(initial) <= 2**31:
            raise ValueError("bad dimensions")
        self.scores = list(initial)

    def apply(self, batch):
        if type(batch) is not tuple:
            raise ValueError("bad batch")
        seen = set()
        for pair in batch:
            if type(pair) is not tuple or len(pair) != 2:
                raise ValueError("bad edit")
            i, value = pair
            if type(i) is not int or not 0 <= i < len(self.scores) or i in seen:
                raise ValueError("bad ID")
            if not _score(value):
                raise ValueError("bad score")
            seen.add(i)
            self.scores[i] = value
        order = sorted((-s, i) for i, s in enumerate(self.scores))
        return tuple(i for _, i in order[:self.k])


class _IDs(tuple):
    pass


class _ID(int):
    pass


def _faulty(fault):
    last_spec = last = None

    class Broken(Pairs):
        def apply(self, batch):
            if fault == "partial":
                batch = batch[:1]
            if fault == "wrap":
                batch = tuple((i, (v + 2**31) % 2**32 - 2**31) for i, v in batch)
            if fault == "discard" and len(batch) == 1:
                i, v = batch[0]
                high = max(self.scores[i], v)
                if sum(s > high for s in self.scores) >= self.k:
                    batch = ()
            answer = super().apply(batch)
            if fault == "ties":
                order = sorted((-s, -i) for i, s in enumerate(self.scores))
                return tuple(-i for _, i in order[:self.k])
            if fault == "empty" and not batch:
                return ()
            if fault == "truncate" and len(self.scores) > 256:
                return tuple(i % 256 for i in answer)
            if fault == "list":
                return list(answer)
            if fault == "tuple subclass":
                return _IDs(answer)
            if fault == "int subclass":
                return tuple(map(_ID, answer))
            if fault == "bool":
                return tuple(bool(i) if i < 2 else i for i in answer)
            if fault == "float":
                return tuple(map(float, answer))
            return answer

    def make(spec):
        nonlocal last_spec, last
        if fault == "reuse" and spec is last_spec:
            return last
        last_spec, last = spec, Broken(spec)
        return last

    return make


def check():
    counts = exercise(Pairs)
    if type(counts) is not dict or not all(
        type(key) is str and type(value) is int and value > 0
        for key, value in counts.items()
    ):
        raise AssertionError("bad audit counts")
    expected = dict(engines=244, calls=10000, updates=343892, empty=583,
                    full=4120, saved_checks=734)
    if counts != expected:
        raise AssertionError(f"unexpected coverage: {counts}")
    for fault in ("list", "tuple subclass", "int subclass", "bool", "float",
                  "ties", "partial", "empty", "discard", "wrap", "truncate", "reuse"):
        try:
            exercise(_faulty(fault))
        except Mismatch:
            continue
        raise AssertionError(f"fault escaped detection: {fault}")
    print("ok", counts)


if __name__ == "__main__":
    check()
