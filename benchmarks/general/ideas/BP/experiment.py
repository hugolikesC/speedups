"""Share compiled byte transformations across fresh inputs and ordered outputs."""


class Direct:
    """Apply the common path once, then map the output tables in order."""

    __slots__ = ("path", "outputs")

    def __init__(self, path, outputs):
        if not (1 <= len(path) <= 64 and 1 <= len(outputs) <= 64):
            raise ValueError("expected 1..64 common stages and 1..64 outputs")
        self.path = path
        self.outputs = outputs

    def apply(self, data):
        if not data:
            return (b"",) * len(self.outputs)
        for table in self.path:
            data = data.translate(table)
        return tuple(map(data.translate, self.outputs))


def _compose(path):
    tables = iter(path)
    merged = next(tables)
    for table in tables:
        merged = merged.translate(table)
    return merged


class Plan(Direct):
    """Buy each reduction in payload passes only after enough input arrives."""

    __slots__ = ("volume", "limit")

    def __init__(self, path, outputs):
        super().__init__(path, outputs)
        self.volume = 0
        self.limit = 256 * len(outputs)

    def apply(self, data):
        outputs = self.outputs
        if not data:
            return (b"",) * len(outputs)
        path = self.path
        if path:
            volume = self.volume + len(data)
            if volume > 256 and len(path) > 1:
                path = self.path = (_compose(path),)
            if volume > self.limit:
                # Fold into every output together. Partial folding would
                # still require the common payload pass for the other outputs.
                outputs = self.outputs = tuple(map(path[0].translate, outputs))
                self.path = ()
            else:
                self.volume = volume
                for table in path:
                    data = data.translate(table)
        return tuple(map(data.translate, outputs))


def examples():
    codes = bytes(range(256))

    # Sensor stretch, response curve and inversion, then three color planes.
    pixels = (bytes(min(255, max(0, (v - 16) * 255 // 219)) for v in codes),
              bytes(v*v // 255 for v in codes), codes[::-1])
    planes = (codes, bytes(255 - abs(2*v - 255) for v in codes), codes[::-1])

    # Fixed-width ASCII keys and a parallel stream of token classes.
    text = (codes.lower(), bytes.maketrans(b"\t\r\n", b"   "))
    views = (bytes.maketrans(b" ", b"_"),
             bytes(1 if 97 <= v <= 122 else 2 if 48 <= v <= 57 else 0
                   for v in codes))

    # Strip event flags and emit queue, severity, retention and priority.
    events = (bytes(v & 15 for v in codes),)
    fields = (bytes(v % 3 for v in codes), bytes(v % 5 for v in codes),
              bytes(30 if v < 8 else 90 for v in codes), bytes(v // 4 for v in codes))
    return (pixels, planes), (text, views), (events, fields)


class _Counted(bytes):
    """Test-only wrapper. Count actual translate calls and receiver lengths."""

    def __new__(cls, data, counts):
        value = super().__new__(cls, data)
        value.counts = counts
        return value

    def translate(self, table):
        self.counts[0] += 1
        self.counts[1] += len(self)
        return _Counted(super().translate(table), self.counts)


def audit(spec, sizes):
    path, outputs = spec
    direct, plan = Direct(*spec), Plan(*spec)
    base, payload, build = [0, 0], [0, 0], [0, 0]
    counted = Plan(tuple(_Counted(t, build) for t in path), outputs)
    decisions = 0
    codes = bytes(range(256))
    for i, n in enumerate(sizes):
        j = i % 256
        data = ((codes[j:] + codes[:j]) * ((n + 255) // 256))[:n]
        expected = direct.apply(data)
        got = plan.apply(data)
        assert got == expected and all(type(x) is bytes for x in got)
        decisions += bool(n and counted.path)
        left = direct.apply(_Counted(data, base))
        right = counted.apply(_Counted(data, payload))
        assert left == right == expected
    return base, payload, build, decisions


def main():
    pixels, text, events = examples()
    pair = (events[0], events[1][:1])
    print("case   p k requests bytes   direct(calls,bytes) payload build decisions")
    for name, spec, sizes in (
        ("pixels", pixels, [4096]*8),
        ("text", text, [32]*64),
        ("events", events, [128]*32),
        ("cold", text, [8]*32),
        ("stop1", pixels, [256, 1]),
        ("stop2", events, [1024, 1]),
        ("thin", events, [1025]),
        ("single", pair, [1]*512),
        ("stop3", pair, [256, 1]),
    ):
        result = audit(spec, sizes)
        print(name, len(spec[0]), len(spec[1]), len(sizes), sum(sizes), *result)


if __name__ == "__main__":
    main()
