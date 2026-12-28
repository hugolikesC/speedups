"""Independent rule, table and splice checks for the parcel log."""

from random import Random

from workload import cases, special


def require(ok, context):
    if not ok:
        raise AssertionError(context)


def same(result, expected):
    require(type(result) is tuple and len(result) == 2 and
            all(type(v) is int for v in result) and result == expected, (result, expected))


def walk(doc, transitions, costs):
    state = score = 0
    for x in doc:
        score += costs[state][x]
        state = transitions[state][x]
    return state, score


def by_fields(doc):
    """Interpret each field by its last explicit setting."""
    lines = doc.split(b"\n")
    total = 0
    for i, line in enumerate(lines):
        flags = [0, 0, 0]
        for field in line.split(b"@")[1:]:
            tag = field[:1]
            if tag in (b"P", b"S"):
                flags[0] = int(tag == b"P")
            elif tag in (b"H", b"R"):
                flags[1] = int(tag == b"H")
            elif tag in (b"T", b"L"):
                flags[2] = int(tag == b"T")
        if i == len(lines) - 1:
            state = flags[0] + 2 * flags[1] + 4 * flags[2] + 8 * line.endswith(b"@")
            return state, total
        total += flags == [1, 1, 0]


def transitions_check(t, c):
    for table, limit in ((t, 16), (c, 2)):
        require(type(table) is tuple and len(table) == 16, limit)
        for row in table:
            require(type(row) is tuple and len(row) == 256 and
                    all(type(v) is int and 0 <= v < limit for v in row), limit)
    for s in range(16):
        prefix = b"".join(tag for bit, tag in enumerate((b"@P", b"@H", b"@T", b"@"))
                          if s & (1 << bit))
        same(walk(prefix, t, c), (s, 0))
        for b in range(256):
            byte = bytes([b])
            expected = by_fields(prefix + byte)
            same((t[s][b], c[s][b]), expected)
            engine = special(prefix, t, c)
            same(engine.replace(len(prefix), len(prefix), byte), expected)


class Replay:
    def __init__(self, doc, t, c):
        self.doc, self.t, self.c = doc, t, c
        self.engine = special(doc, t, c)
        self.saved = []
        self.verify(self.engine.value())

    def verify(self, answer):
        expected = walk(self.doc, self.t, self.c)
        same(answer, expected)
        same(self.engine.value(), expected)
        same(self.engine.value(), expected)
        self.saved.append((answer, expected))
        return expected

    def edit(self, start, stop, data):
        require(type(start) is type(stop) is int and 0 <= start <= stop <= len(self.doc)
                and type(data) is bytes, (start, stop))
        self.doc = self.doc[:start] + data + self.doc[stop:]
        return self.verify(self.engine.replace(start, stop, data))

    def finish(self):
        del self.engine
        for answer, expected in self.saved:
            same(answer, expected)


def generated(seed):
    (doc, t, c, edits), = cases(seed).values()
    require(type(doc) is bytes and type(edits) is list and len(edits) == 96, seed)
    transitions_check(t, c)
    run = Replay(doc, t, c)
    sizes, kinds = [len(doc)], set()
    for i, edit in enumerate(edits):
        start, stop, data = edit
        require(type(edit) is tuple and len(data) <= 262144 and data != run.doc[start:stop], i)
        kinds.add((start < stop, bool(data)))
        previous = run.engine.value()[1]
        state, score = run.edit(*edit)
        require((state >= 8) if i % 8 in (0, 5) else state == 0, (i, state))
        if i % 8 == 2:
            require(abs(score - previous) == 1, i)
        sizes.append(len(run.doc))
    run.finish()
    require(len(kinds) == 3 and max(sizes) <= 262144, kinds)
    require(2000000 <= sum(sizes) <= 12000000, sizes)
    print(f"seed {seed} OK, {len(edits)} edits, {sum(sizes)} total bytes, final {(state, score)}")
    return t, c


def stress(seed, t, c):
    rng = Random(seed)
    a = Replay(b"@P@\nH\n" + b"@@P@H@T@L\n" * 20 + b"@P@H@", t, c)
    b = Replay(b"\xff" * 4093 + b"@P@H\n" + bytes(range(256)), t, c)
    same(a.edit(3, 4, b""), (11, 21))
    same(a.edit(3, 3, b"\n"), (11, 20))
    override = a.doc.index(b"@L") + 1
    same(a.edit(override, override + 1, b"T"), (11, 19))
    same(a.edit(override, override + 1, b"L"), (11, 20))
    same(b.edit(4096, 4097, b"R"), (0, 0))
    same(b.edit(4096, 4097, b"H"), (0, 1))
    status = len(a.doc) - 2
    same(a.edit(status, status + 1, b"R"), (9, 20))
    same(a.edit(status, status + 1, b"H"), (11, 20))
    same(a.edit(len(a.doc), len(a.doc), b"\n"), (0, 21))
    same(a.edit(len(a.doc) - 1, len(a.doc), b""), (11, 20))
    same(a.edit(len(a.doc), len(a.doc), b"T\n"), (0, 20))
    for i in range(240):
        run = a if i % 2 else b
        n = len(run.doc)
        x = rng.randrange(n + 1)
        y = x + rng.randrange(min(89, n - x) + 1)
        payload = bytes(rng.randrange(256) for _ in range(rng.randrange(64)))
        if i % 31 == 0:
            x, y, payload = 0, n, b""
        elif i % 17 == 0:
            x, y, payload = 0, n, b"@P@H@\n@S@H\r\n" * 80 + b"@H@P"
        elif i % 7 == 0:
            x, y, payload = n, n, b"@P@H@\n@"
        elif i % 3 == 0:
            payload = rng.choice((b"", b"@", b"\n", b"@@P@H", b"@T@L", b"@P@\rH\n"))
        result = run.edit(x, y, payload)
        same(result, by_fields(run.doc))
    for run in (a, b):
        run.edit(0, 0, b"")
        same(run.edit(0, len(run.doc), b""), (0, 0))
        run.finish()


if __name__ == "__main__":
    for seed in (1, 2):
        stress(seed, *generated(seed))
    print("state, byte, splice and retention checks OK")
