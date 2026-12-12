"""Exact writers for fixed labels and a tuple of int, str or None values."""
from itertools import compress
from json import JSONEncoder
from operator import itemgetter, ne

_dump = JSONEncoder(check_circular=False, ensure_ascii=True,
                    allow_nan=False, separators=(",", ":")).encode


def _wire(rows):
    return (_dump(rows) + "\n").encode("ascii")


def _order(names):
    indices = sorted(range(len(names)), key=names.__getitem__)
    labels = [names[i] for i in indices]
    if len(indices) > 1:
        return labels, itemgetter(*indices)
    return labels, lambda values: values


class Whole:
    def __init__(self, names):
        self.labels, self.pick = _order(names)

    def encode(self, values):
        return _wire(list(zip(self.labels, self.pick(values))))


class Unchanged(Whole):
    previous = None

    def encode(self, values):
        if values != self.previous:
            self.reply = _wire(list(zip(self.labels, self.pick(values))))
            self.previous = values
        return self.reply


def _scalar(value):
    if type(value) is int:
        return str(value)
    return "null" if value is None else _dump(value)


class Fragments:
    """Remember the previous tuple and exact pieces of the previous document."""
    previous = None

    def __init__(self, names):
        labels, self.pick = _order(names)
        # Even slots cover punctuation and escaped labels. Each value has one odd slot.
        parts = [""] * (2 * len(labels) + 1)
        if labels:
            parts[:-1:2] = ["],[" + _dump(k) + "," for k in labels]
            parts[0] = "[" + parts[0][2:]
            parts[-1] = "]]\n"
        else:
            parts[0] = "[]\n"
        self.parts = parts
        self.indices = range(len(labels))

    def encode(self, values):
        old = self.previous
        if old == values:
            return self.reply
        ordered = self.pick(values)
        if old is None:
            self.parts[1::2] = map(_scalar, ordered)
        else:
            changed = compress(self.indices, map(ne, self.ordered, ordered))
            parts = self.parts
            for i in changed:
                parts[2 * i + 1] = _scalar(ordered[i])
        self.previous = values
        self.ordered = ordered
        self.reply = "".join(self.parts).encode("ascii")
        return self.reply


class Blocks:
    """Serialize whole groups of eight rows and reuse unmodified groups."""
    previous = None

    def __init__(self, names):
        labels, self.pick = _order(names)
        self.groups = [(i, labels[i:i+8]) for i in range(0, len(labels), 8)]
        self.saved = [None] * len(self.groups)
        self.pieces = [""] * len(self.groups)

    def encode(self, values):
        if self.previous == values:
            return self.reply
        ordered = self.pick(values)
        for j, (i, labels) in enumerate(self.groups):
            block = ordered[i:i+8]
            if self.saved[j] != block:
                self.pieces[j] = _dump(list(zip(labels, block)))[1:-1]
                self.saved[j] = block
        self.previous = values
        self.reply = ("[" + ",".join(self.pieces) + "]\n").encode("ascii")
        return self.reply


def check():
    import json
    import random

    rng = random.Random(2140)
    pool = (0, 1, 10**18, -10**18, None, "\n", "{}", "\\", "\t\0", '"', "\ud800",
            "\U00010000", "\ud800\udc00", "名")
    for size in (0, 1, 2, 7, 8, 9, 31, 32, 55, 129, 180):
        names = [f'{i}/{rng.choice(pool)}' for i in range(size)]
        if size >= 7:
            names[:4] = ["", "\ud800\udc00", "\U00010000", '"']
        rng.shuffle(names)
        methods = [cls(tuple(names)) for cls in (Whole, Unchanged, Fragments, Blocks)]
        values = [rng.choice(pool) for _ in names]
        for step in range(120):
            for i in rng.sample(range(size), (0, min(1, size), size // 3, size)[step % 4]):
                values[i] = rng.choice(pool)
            rows = [[k, v] for k, v in sorted(zip(names, values))]
            expected = (json.dumps(rows, separators=(",", ":"), allow_nan=False) + "\n").encode()
            for obj in methods:
                got = obj.encode(tuple(values))
                if type(got) is not bytes or got != expected:
                    raise ValueError((type(obj), size, step))
    print("Four writers matched 1,320 complete documents each.")


if __name__ == "__main__":
    check()
