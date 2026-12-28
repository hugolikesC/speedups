"""Differential checks against a full table walk after each splice."""

from random import Random

from workload import cases, special


def walk(raw, transitions, costs):
    state = total = 0
    for b in raw:
        total += costs[state][b]
        state = transitions[state][b]
    return state, total


def exact(got, want):
    assert type(got) is tuple and got == want, (got, want)
    assert all(type(v) is int for v in got)


def check_tables(transitions, costs):
    for table in (transitions, costs):
        assert type(table) is tuple and len(table) == 8
        for row in table:
            assert type(row) is tuple and len(row) == 256
            assert all(type(x) is int for x in row)
    for s, unit in enumerate((1, 8, 0, 0, -1, -8, 0, 0)):
        for byte in range(253):
            assert transitions[s][byte] == s and costs[s][byte] == unit * byte
        assert transitions[s][253:] == (s ^ 1, s ^ 2, s ^ 4)
        assert costs[s][253:] == (0, 0, 0)


def replay(raw, transitions, costs, edits):
    assert type(raw) is bytes and len(raw) <= 256 * 1024
    engine = special(raw, transitions, costs)
    expected = walk(raw, transitions, costs)
    exact(engine.value(), expected)
    saved = [(engine.value(), expected)]
    kinds = set()
    total = len(raw)
    for edit in edits:
        assert type(edit) is tuple
        i, j, data = edit
        assert type(i) is int and type(j) is int and 0 <= i <= j <= len(raw)
        assert type(data) is bytes and len(data) <= 256 * 1024
        kinds.add((i < j, bool(data)))
        raw = raw[:i] + data + raw[j:]
        assert len(raw) <= 256 * 1024
        expected = walk(raw, transitions, costs)
        reply = engine.replace(i, j, data)
        exact(reply, expected)
        exact(engine.value(), expected)
        saved.append((reply, expected))
        total += len(raw)
    del engine
    for reply, expected in saved:
        exact(reply, expected)
    return total, kinds


def stress(seed, transitions, costs):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def events(n):
        return bytes(draw(256) if draw(2) else 253 + draw(3) for _ in range(n))

    docs = [b"", bytes(range(256)) * 2]
    engines = [special(raw, transitions, costs) for raw in docs]
    for step in range(256):
        k = step % 2
        raw = docs[k]
        if step % 48 < 2:
            edit = 0, len(raw), b""
        elif step % 48 < 4:
            edit = 0, 0, events(400)
        else:
            i = draw(len(raw) + 1)
            j = i + draw(min(80, len(raw) - i) + 1)
            edit = i, j, events(draw(80))
        i, j, data = edit
        docs[k] = raw[:i] + data + raw[j:]
        exact(engines[k].replace(*edit), walk(docs[k], transitions, costs))
        for engine, doc in zip(engines, docs):
            exact(engine.value(), walk(doc, transitions, costs))


def main():
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and list(samples) == ["feed-drive-log"]
        assert samples == cases(seed)
        initial, transitions, costs, edits = samples["feed-drive-log"]
        assert type(edits) is list and 56 <= len(edits) <= 104
        check_tables(transitions, costs)
        total, kinds = replay(initial, transitions, costs, edits)
        assert 2_000_000 <= total <= 12_000_000
        assert {(False, True), (True, False), (True, True)} <= kinds
        stress(seed, transitions, costs)
        print(f"seed {seed} | {len(edits)} edits | {total} bytes across all versions")

    # A silent edit must survive until an earlier clutch switch is removed.
    replay(b"\xfe" + bytes([12]) * 8192 + b"\xff\xfd\x09", transitions, costs,
           [(50, 275, b"\x07" * 40), (0, 1, b""), (0, 0, b"\xfe")])

    # Equal totals can hide different pulse order until a later split.
    replay(bytes([10, 1, 2, 255, 8, 7]), transitions, costs,
           [(1, 3, bytes([2, 1])), (2, 2, b"\xff"), (3, 4, b"\xfe\x02\xfe")])

    # Enter the same mixed log from every possible mode, then undo the prefix.
    tape = bytes([4, 253, 2, 255, 1, 254, 20])
    switches = (253, 254, 255)
    for state in range(8):
        prefix = bytes(c for i, c in enumerate(switches) if state & (1 << i))
        replay(tape, transitions, costs, [(0, 0, prefix), (0, len(prefix), b"")])
    assert walk(tape, transitions, costs) == (7, 12)
    assert walk(b"\xfe" + tape, transitions, costs) == (5, -160)


if __name__ == "__main__":
    main()
