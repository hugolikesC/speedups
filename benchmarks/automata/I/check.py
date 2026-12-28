"""Compare editor updates, a plain byte walker and direct tokenization."""

from itertools import product
from random import Random
import re

from workload import cases, special


def walk(doc, transitions, costs, state=0):
    score = 0
    for byte in doc:
        score += costs[state][byte]
        state = transitions[state][byte]
    return state, score


def tokens(doc, state=0):
    # A preceding CR was already counted before entering this chunk.
    text = b"\r" + doc if state else doc
    return int(text.endswith(b"\r")), len(re.findall(rb"\r\n|[\r\n]", text)) - state


def same(got, expected):
    assert type(got) is tuple and tuple(map(type, got)) == (int, int)
    assert got == expected, (got, expected)


class Replay:
    def __init__(self, initial, transitions, costs):
        self.doc = initial
        self.tables = transitions, costs
        self.editor = special(initial, transitions, costs)
        self.saved = []
        self.verify(self.editor.value())

    def verify(self, result):
        expected = walk(self.doc, *self.tables)
        same(expected, tokens(self.doc))
        same(result, expected)
        same(self.editor.value(), expected)
        same(self.editor.value(), expected)
        self.saved.append((result, expected))

    def edit(self, start, stop, data):
        assert type(start) is type(stop) is int and 0 <= start <= stop <= len(self.doc)
        assert type(data) is bytes
        self.doc = self.doc[:start] + data + self.doc[stop:]
        self.verify(self.editor.replace(start, stop, data))

    def finish(self):
        del self.editor
        for result, expected in self.saved:
            same(result, expected)


def boundaries(transitions, costs):
    for n in range(7):
        for seq in product((0, 10, 13), repeat=n):
            doc = bytes(seq)
            for entry in (0, 1):
                wanted = tokens(doc, entry)
                for cut in range(n + 1):
                    p, left = walk(doc[:cut], transitions, costs, entry)
                    q, right = walk(doc[cut:], transitions, costs, p)
                    same((q, left + right), wanted)

    # All short spans and both neighbors, including absence at either end.
    edges = (b"", b"\r", b"\n", b"\xff")
    spans = edges + tuple(a + b for a, b in product(edges[1:], repeat=2))
    for left, right, old in product(edges, edges, spans):
        run = Replay(left + old + right, transitions, costs)
        p = len(left)
        for new in spans:
            run.edit(p, p + len(old), new)
            run.edit(p, p + len(new), old)
        run.finish()


def stress(seed, transitions, costs):
    rng = Random(seed)
    raw = bytes(range(256))
    a = Replay(b"\r\n", transitions, costs)
    b = Replay(raw, transitions, costs)
    for edit in [(1, 1, b"X"), (1, 1, b"\n"), (3, 3, b"\r"),
                 (2, 3, b""), (1, 3, b""), (1, 1, b"\0\r"), (0, 2, b"\xff")]:
        a.edit(*edit)
    for i in range(480):
        a, b = b, a
        n = len(a.doc)
        p = rng.randint(0, n)
        if i % 53 == 0:
            a.edit(0, n, b"")
        elif i % 19 == 0:
            a.edit(p, p, b"\n" + raw * 4 + b"\r")
        elif i % 7 == 0:
            a.edit(p, n, rng.choice((b"", b"\r", b"\n")))
        else:
            data = rng.choice((b"", b"\n", b"\r", b"\n\r", rng.randbytes(40)))
            a.edit(p, rng.randint(p, min(p + 80, n)), data)
        same(b.editor.value(), b.saved[-1][1])
    a.finish()
    b.finish()


def check(seed):
    samples = cases(seed)
    assert list(samples) == ["source-lines"] and cases(seed) == samples
    initial, transitions, costs, edits = samples["source-lines"]
    for table in (transitions, costs):
        assert type(table) is tuple and len(table) == 2
        for row in table:
            assert type(row) is tuple and len(row) == 256
            assert all(type(x) is int and x in (0, 1) for x in row)
    for entry, byte in product(range(2), range(256)):
        single = bytes((byte,))
        same(walk(single, transitions, costs, entry), tokens(single, entry))
    if seed == 1:
        boundaries(transitions, costs)
    stress(seed, transitions, costs)

    assert type(initial) is bytes and type(edits) is list and 56 <= len(edits) <= 104
    run = Replay(initial, transitions, costs)
    sizes = [len(initial)]
    kinds = set()
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 3
        start, stop, data = edit
        assert len(data) <= 256 * 1024 and run.doc[start:stop] != data
        kinds.add((start != stop, bool(data)))
        run.edit(*edit)
        sizes.append(len(run.doc))
    assert kinds == {(False, True), (True, False), (True, True)}
    assert {result[0] for result, _ in run.saved} == {0, 1}
    assert max(sizes) <= 256 * 1024 and 2_000_000 <= sum(sizes) <= 12_000_000
    run.finish()
    print(f"seed {seed} passed, {len(edits)} edits, {sum(sizes):,} bytes, final {run.saved[-1][0]}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable the checks")
    for test_seed in (1, 2):
        check(test_seed)
