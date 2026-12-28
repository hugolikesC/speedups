"""Reference walks, split checks and editable manifest tests."""

from itertools import product
from random import Random

from workload import _BLOCK, _prepend, _summary, cases, special


def walk(data, transitions, costs, state=0):
    score = 0
    for b in data:
        score += costs[state][b]
        state = transitions[state][b]
    return state, score


def same(value, expected):
    assert type(value) is tuple and value == expected, (value, expected)
    assert all(type(x) is int for x in value)


def rules(transitions, costs):
    for table in (transitions, costs):
        assert type(table) is tuple and len(table) == 4
        for row in table:
            assert type(row) is tuple and len(row) == 256
            assert all(type(x) is int for x in row)
    for state in range(4):
        for byte in range(256):
            if state & 2:
                expected = (state & 1, 0)
            elif byte == 92:
                expected = (state | 2, 0)
            elif byte == 34:
                expected = (state ^ 1, 0)
            else:
                expected = (state, int(state == 0 and byte == 44))
            same(walk(bytes([byte]), transitions, costs, state), expected)


def splits(transitions, costs):
    def check(data, points):
        expected = tuple(walk(data, transitions, costs, s) for s in range(4))
        got = _summary(data)
        assert len(got) == 4
        for pair, reference in zip(got, expected):
            same(pair, reference)
        for cut in points:
            assert _prepend(_summary(data[:cut]), _summary(data[cut:])) == expected

    for size in range(7):
        for row in product((0, 34, 44, 92), repeat=size):
            check(bytes(row), range(size + 1))
    check(bytes(range(256)), range(257))
    for k in (_BLOCK - 1, _BLOCK, _BLOCK + 1):
        for tail in (b"", b',",', b'",,', b"\xff,\0\\\n,"):
            check(b"\\" * k + tail, (1, k - 1, k, k + len(tail)))


class Checked:
    def __init__(self, data, transitions, costs):
        self.data, self.transitions, self.costs = data, transitions, costs
        self.engine = special(data, transitions, costs)
        self.kept = []
        self.check(self.engine.value())

    def check(self, reply):
        expected = walk(self.data, self.transitions, self.costs)
        same(reply, expected)
        same(self.engine.value(), expected)
        same(self.engine.value(), expected)
        self.kept.append((reply, expected))

    def edit(self, i, j, patch):
        assert type(i) is int and type(j) is int and type(patch) is bytes
        assert 0 <= i <= j <= len(self.data)
        self.data = self.data[:i] + patch + self.data[j:]
        self.check(self.engine.replace(i, j, patch))

    def release(self):
        del self.engine
        for reply, expected in self.kept:
            same(reply, expected)


def replay(seed):
    samples = cases(seed)
    assert list(samples) == ["manifest-commas"] and samples == cases(seed)
    initial, transitions, costs, edits = samples["manifest-commas"]
    assert type(initial) is bytes and type(edits) is list and 56 <= len(edits) <= 104
    rules(transitions, costs)
    log = Checked(initial, transitions, costs)
    total = peak = len(initial)
    base_score = 5 * initial.count(b"\n")
    final_score = base_score + 10  # complete the tail and add the header
    kinds = set()
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 3
        i, j, patch = edit
        assert len(patch) <= 256 * 1024
        kinds.add((i < j, bool(patch)))
        log.edit(i, j, patch)
        state, score = log.engine.value()
        if state == 1:
            # An open quote hides two separators here. Each later row now
            # contributes its location comma and any quoted description comma.
            later = log.data[log.data.index(b"\n", i) + 1:]
            lost = 2 + 4 * later.count(b"\n") - later.count(b'"lot-')
            assert score == final_score - lost
        total += len(log.data)
        peak = max(peak, len(log.data))
    answers = [answer for answer, _ in log.kept]
    assert answers[:3] == [(3, base_score + 2), (2, base_score + 4), (0, base_score + 5)]
    assert sum(state == 1 for state, _ in answers) == 16
    assert answers[-1] == (0, final_score)
    assert all(walk(row, transitions, costs) == (0, 5) for row in log.data.splitlines())
    assert {(True, False), (False, True), (True, True)} <= kinds
    assert 2_000_000 <= total <= 12_000_000 and peak <= 256 * 1024
    log.release()
    print(f"seed {seed} passed, {len(edits)} repairs, {total} bytes across snapshots")
    return transitions, costs


def suffix_contexts(transitions, costs):
    # Every group has one visible comma for either initial quote bit.
    # A pending escape can consume the first one without counting it.
    log = Checked(b"x" * _BLOCK + b',","' * _BLOCK, transitions, costs)
    for marker, expected in ((b'x"', (1, _BLOCK)), (b"x\\", (0, _BLOCK - 1)),
                             (b'"\\', (1, _BLOCK)), (b"xx", (0, _BLOCK))):
        log.edit(_BLOCK - 2, _BLOCK, marker)
        same(log.engine.value(), expected)
    log.release()


def stress(seed, transitions, costs):
    unit = Random(seed).random

    def pick(n):
        return int(unit() * n)

    def noise(n):
        return bytes(pick(256) for _ in range(n))

    logs = (Checked(b"", transitions, costs),
            Checked(bytes(range(256)) * 25, transitions, costs))
    for step in range(320):
        log = logs[step % 2]
        n = len(log.data)
        i = pick(n + 1)
        j = min(n, i + pick(230))
        patch = noise(pick(201))
        mode = (step // 2) % 32
        if mode == 0:
            i, j, patch = 0, n, b"," * (5 * _BLOCK) + noise(_BLOCK)
        elif mode == 1:
            i, j, patch = 0, 0, b'"'
        elif mode == 2:
            i, j, patch = 0, 0, b"\\" * (_BLOCK + 1)
        elif mode == 3:
            i, j, patch = _BLOCK, _BLOCK + 1, b""
        elif mode in (5, 6):
            i, j, patch = n, n, b'\\' if mode == 5 else b'"\0\xff,'
        elif mode == 9:
            patch = log.data[i:j]
        elif mode == 12:
            i, j, patch = 0, 0, b""
        elif mode == 17:
            i, j, patch = 1, n - 1, b"\\,"
        elif mode == 25:
            i, j, patch = 0, n, b""
        log.edit(i, j, patch)
    for log in logs:
        log.release()


if __name__ == "__main__":
    for trial in (1, 2):
        tables = replay(trial)
        stress(trial, *tables)
    splits(*tables)
    suffix_contexts(*tables)
    print("interleaved binary edits and four-state split checks passed")
