"""Compare the editable word counter with a table walk and an independent regex."""

from random import Random
import re

from workload import cases, special


def _walk(data, transitions, costs):
    state = score = 0
    for b in data:
        score += costs[state][b]
        state = transitions[state][b]
    return state, score


def _oracle(data):
    state = 0
    if data[-1:].isalnum():
        state = 1
    elif data[-1:] in (b"'", b"-") and data[-2:-1].isalnum():
        state = 2
    words = re.findall(rb"[A-Za-z0-9]+(?:['-][A-Za-z0-9]+)*", data)
    return state, len(words)


def _equal(answer, expected):
    assert type(answer) is tuple and len(answer) == 2
    assert all(type(n) is int for n in answer)
    assert answer == expected, (answer, expected)


class _Replay:
    def __init__(self, initial, tables):
        self.data = initial
        self.tables = tables
        self.engine = special(initial, *tables)
        self.replies = []
        self.check(self.engine.value())

    def check(self, answer):
        expected = _walk(self.data, *self.tables)
        _equal(expected, _oracle(self.data))
        for got in (answer, self.engine.value(), self.engine.value()):
            _equal(got, expected)
        self.replies.append((answer, expected))

    def edit(self, start, stop, data):
        assert type(start) is type(stop) is int and type(data) is bytes
        assert 0 <= start <= stop <= len(self.data)
        self.data = self.data[:start] + data + self.data[stop:]
        self.check(self.engine.replace(start, stop, data))

    def close(self):
        del self.engine
        for answer, expected in self.replies:
            _equal(answer, expected)


def _bulletin(seed):
    samples = cases(seed)
    assert list(samples) == ["trail-report-words"] and samples == cases(seed)
    initial, transitions, costs, edits = samples["trail-report-words"]
    assert type(initial) is bytes and type(edits) is list and 56 <= len(edits) <= 104
    tables = transitions, costs
    for table in tables:
        assert type(table) is tuple and len(table) == 3
        for row in table:
            assert type(row) is tuple and len(row) == 256
            assert all(type(x) is int and 0 <= x < 3 for x in row)

    run = _Replay(initial, tables)
    sizes = [len(initial)]
    kinds = set()
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 3
        start, stop, data = edit
        assert len(data) <= 256 * 1024 and run.data[start:stop] != data
        kinds.add((start != stop, bool(data)))
        run.edit(*edit)
        sizes.append(len(run.data))
    assert {(False, True), (True, False), (True, True)} <= kinds
    assert max(sizes) <= 256 * 1024 and 2_000_000 <= sum(sizes) <= 12_000_000
    print(f"seed {seed} | {len(edits)} edits, {sum(sizes)} bytes, final {run.engine.value()}")
    run.close()
    return tables


def _boundaries(tables):
    # Exercise every byte from each source state.
    for prefix in (b"", b"A", b"9-"):
        run = _Replay(prefix, tables)
        for b in range(256):
            run.edit(len(prefix), len(run.data), bytes([b]))
        run.close()

    run = _Replay(b"a-X-", tables)
    run.edit(2, 3, b"")
    run.edit(3, 3, b"2")
    run.edit(1, 2, b"")
    run.edit(0, 3, b"abc")  # Same answer, but a later deletion distinguishes it.
    run.edit(2, 3, b"")
    run.edit(0, 2, b"a-X")
    run.edit(0, 1, b"")  # The second surviving byte now starts a word.
    run.close()

    for cut, paste in ((0, 65), (0, 66), (63, 0), (64, 0)):
        run = _Replay(b"Y-a-'Z2 " * 64, tables)
        run.edit(200, 200, b"x")
        run.edit(200, 201, b"")
        run.edit(202, 202 + cut, b"X" * paste)
        run.edit(len(run.data) - 1, len(run.data), b"'")
        run.edit(0, 0, b"\xff-")
        run.close()

    # The retained prefix or suffix can straddle an old typing gap.
    for at in (4, 296):
        run = _Replay(b"a-b " * 75, tables)
        run.edit(at, at, b"x")
        run.edit(50, 250, b"-2")
        run.close()


def _binary(seed, tables):
    rng = Random(seed)
    runs = [_Replay(b"", tables), _Replay(bytes(range(256)), tables)]
    for i in range(240):
        run = runs[i % 2]
        n = len(run.data)
        start = rng.randrange(n + 1)
        stop = min(n, start + rng.choice((0, 1, 2, 64, 129)))
        length = rng.choice((0, 1, 2, 64, 129, stop - start))
        payload = rng.randbytes(length) if i % 3 else bytes(rng.choices(b"9X '-\xff", k=length))
        run.edit(start, stop, payload)
    for run in runs:
        run.edit(0, len(run.data), b"")
        run.edit(0, 0, b"")
        run.edit(0, 0, b"can't stop-a-b--12'")
        run.close()


if __name__ == "__main__":
    for _seed in (1, 2):
        _tables = _bulletin(_seed)
        _binary(_seed, _tables)
    _boundaries(_tables)
    print("All word boundary checks passed.")
