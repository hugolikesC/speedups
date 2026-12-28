"""Exact grouping of byte maps on the image of a shared transformation."""

from operator import itemgetter
from random import Random


def compose(path):
    it = iter(path)
    common = next(it)
    for t in it:
        common = common.translate(t)
    return common


def groups(tables, signatures):
    """One left-to-right dictionary insertion attempt per output."""
    indices, representatives, order = {}, [], []
    for table, signature in zip(tables, signatures):
        j = indices.setdefault(signature, len(indices))
        if j == len(representatives):
            representatives.append(table)
        order.append(j)
    if len(indices) == len(tables):
        return tables, None
    # Repetition implies at least two positions, so itemgetter gives a tuple.
    return tuple(representatives), itemgetter(*order)


class Engine:
    """Comparative implementation with explicit counters for non-translation work."""

    def __init__(self, method, path, outputs):
        self.method = method
        self.path = path
        self.out = outputs
        self.k = len(outputs)
        self.restore = None
        self.volume = self.decisions = 0
        self.reach = self.key_width = self.folds = self.pushes = 0
        if method in ("eager", "intern"):
            self.fold()
            self.push()
            if method == "intern":
                self.key_width = 256
                self.out, self.restore = groups(self.out, self.out)

    def fold(self):
        if len(self.path) > 1:
            self.path = (compose(self.path),)
            self.folds += 1

    def push(self):
        self.out = tuple(map(self.path[0].translate, self.out))
        self.path = ()
        self.pushes += 1

    def project(self):
        domain = bytes(dict.fromkeys(self.path[0]))
        self.reach = len(domain)
        if self.reach <= 128:
            self.key_width = self.reach
            self.out, self.restore = groups(self.out, map(domain.translate, self.out))

    def apply(self, data):
        if not data:
            return (b"",) * self.k
        if self.path and self.method != "direct":
            self.decisions += 1
            n = self.volume + len(data)
            if self.volume <= 256 < n:
                self.fold()
                if self.method == "project" and self.k > 1:
                    self.project()
            if n > 256 * len(self.out):
                self.push()
            else:
                self.volume = n
        for t in self.path:
            data = data.translate(t)
        values = tuple(map(data.translate, self.out))
        if self.restore is None:
            return values
        return self.restore(values)


class Counted(bytes):
    """Test-only call and receiver-length accounting, including compositions."""

    def __new__(cls, value, counter):
        obj = super().__new__(cls, value)
        obj.counter = counter
        return obj

    def translate(self, table):
        self.counter[0] += 1
        self.counter[1] += len(self)
        return Counted(super().translate(table), self.counter)


def indexed(path, outputs, data):
    for t in path:
        data = bytes(t[x] for x in data)
    return tuple(bytes(t[x] for x in data) for t in outputs)


def run(spec, requests, report=False):
    path, outputs = spec
    expected = [indexed(path, outputs, data) for data in requests]
    saved = []
    for name in ("direct", "online", "eager", "intern", "project"):
        payload, build = [0, 0], [0, 0]
        plain = Engine(name, path, outputs)
        counted = Engine(name, tuple(Counted(t, build) for t in path), outputs)
        answers = []
        restored = 0
        for data, want in zip(requests, expected):
            actual = plain.apply(data)
            if data and plain.restore is not None:
                restored += len(outputs)
            assert type(actual) is tuple and all(type(v) is bytes for v in actual)
            assert actual == want == counted.apply(Counted(data, payload))
            answers.append(actual)
        saved.append(answers)
        k = len(outputs)
        # Projected keys use plain bytes and each require a separate translation.
        keys = k if plain.key_width else 0
        key_bytes = keys * plain.key_width
        prep = key_bytes if name == "project" else 0
        reads = 256 if plain.reach else 0
        total = payload[1] + build[1] + prep
        calls = payload[0] + build[0] + (keys if prep else 0)
        if report:
            print(name, total, calls, payload[1], build[1], prep, reads, plain.reach,
                  keys, key_bytes, plain.decisions, plain.folds, plain.pushes, restored)
        del plain, counted
    assert all(answers == expected for answers in saved)


def terrain(seed, rare=False):
    """Each movement profile has a unique rule for an unavailable tile class."""
    rng = Random(seed)
    raw = list(range(256))
    rng.shuffle(raw)
    if rare:
        # Only the last cell in the last request exposes the distinguishing cost.
        path = (bytes(x % 128 for x in raw),)
        outputs = tuple(bytes([3]*127 + [i + 1] + [0]*128) for i in range(32))
        common = [x for x in range(256) if path[0][x] != 127]
        chunks = [bytes(rng.choices(common, k=8192)), bytes([raw.index(127)])]
        return (path, outputs), chunks

    path = (bytes(raw), bytes(x % 8 for x in range(256)))
    profiles = [bytes([i + 1] + [rng.randrange(1, 32) for _ in range(7)])
                for i in range(4)]
    order = list(range(4))*8
    rng.shuffle(order)
    outputs = tuple(profiles[j] + bytes([i]) + rng.randbytes(247)
                    for i, j in enumerate(order))
    return (path, outputs), [rng.randbytes(512), rng.randbytes(2048)]


def checks():
    rng = Random(373)
    # Both sides of the projection guard, the last possible map, duplicates,
    # empty calls, one output, and cases where the first chunk skips both phases.
    for r in (1, 7, 128, 129, 256):
        path = (bytes(x % r for x in range(256)),)
        t = rng.randbytes(256)
        u = bytes([t[0] ^ 1]) + t[1:]
        for outputs in ((t,), (t, t), (u, t, u, t), (t, u), (t,)*64):
            run((path, outputs), [b"", rng.randbytes(256), b"x", rng.randbytes(800), b""])
            run((path, outputs), [rng.randbytes(1025)])
    a, b = terrain(619)[0], terrain(721, True)[0]
    x, y = Engine("project", *a), Engine("project", *b)
    for n in (16, 241, 780, 0, 1024):
        data = rng.randbytes(n)
        assert x.apply(data) == indexed(*a, data)
        assert y.apply(data) == indexed(*b, data)


def main():
    print("method bytes calls payload build project read rank keys keyBytes decisions folds pushes restored")
    for seed in (107, 211):
        spec, chunks = terrain(seed)
        flat, rare = terrain(seed, True)
        for label, tables, data in (
            ("map", spec, chunks[:1]),
            ("stream", spec, chunks),
            ("late", spec, [chunks[0][:256], chunks[1][:768]]),
            ("cold", spec, [chunks[0][:64]]),
            ("rare", flat, rare),
        ):
            print(seed, label, [len(chunk) for chunk in data])
            run(tables, data, True)
    checks()
    print("All five methods match independent indexing and saved replies.")


if __name__ == "__main__":
    main()
