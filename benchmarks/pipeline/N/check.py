"""Check both executions against raw sensor records and the exact JSON wire."""

import json
from collections import Counter
from itertools import product

from app import case, direct


def _expected(raw):
    """Evaluate by room using a tally of individual fault descriptions."""
    board = {}
    states = Counter()
    affected_total = missing_total = 0
    for room in range(12):
        base = 24 * room
        prefix = f"room/{room + 1:02d}/"
        low, high, dry, damp = raw[base:base + 4]
        tally = Counter()
        affected = 0
        for p in range(10):
            start = base + 4 + 2 * p
            t, h = raw[start:start + 2]
            faults = []
            for value, lo, hi, below, above, absent in (
                (t, low, high, "cold", "hot", "T?"),
                (h, dry, damp, "dry", "damp", "RH?"),
            ):
                if value is None:
                    faults.append(absent)
                elif not lo <= value <= hi:
                    faults.append(below if value < lo else above)
            if faults:
                affected += 1
                tally.update(faults)
            board[prefix + f"probe/{p + 1:02d}"] = "/".join(faults) or None
        missing = tally.pop("T?", 0) + tally.pop("RH?", 0)
        if missing == 20:
            state = "offline"
        elif any(freq > 1 for freq in tally.values()):
            state = "alarm"
        elif missing or tally:
            state = "watch"
        else:
            state = "clear"
        board[prefix + "summary/affected"] = affected
        board[prefix + "summary/missing"] = missing
        board[prefix + "summary/state"] = state
        affected_total += affected
        missing_total += missing
        states[state] += 1
    board["site/affected-probes"] = affected_total
    board["site/missing-channels"] = missing_total
    for state in ("watch", "alarm", "offline"):
        board[f"site/{state}-rooms"] = states[state]
    return board


def _wire(rows):
    text = json.dumps(sorted(rows), ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")


def _scalar(v):
    return v is None or type(v) is str or (type(v) is int and abs(v) <= 10**18)


def _structure(initial, nodes, targets, names, frames):
    m = len(initial)
    assert all(type(obj) is tuple for obj in (initial, nodes, targets, names))
    assert 30 <= m <= 1200 and all(map(_scalar, initial))
    assert 150 <= len(nodes) <= 2600
    assert type(frames) is list and 70 <= len(frames) <= 160 and frames[0] == {}
    assert 20000 <= len(nodes) * len(frames) <= 160000
    assert 32 <= len(targets) == len(names) == len(set(names)) <= 180
    assert all(type(name) is str for name in names)
    assert all(type(i) is int and 0 <= i < m + len(nodes) for i in targets)
    used = set(targets)
    for j in reversed(range(len(nodes))):
        assert type(nodes[j]) is tuple
        fn, parents = nodes[j]
        assert m + j in used and callable(fn) and type(parents) is tuple
        assert all(type(i) is int and 0 <= i < m + j for i in parents)
        used.update(parents)
    assert len(used) == m + len(nodes)


def _replay(initial, nodes, targets, names, frames):
    panel = direct(initial, names)
    raw = list(initial)
    retained = []
    boards = []
    input_deltas = []
    changed_frames = changed_targets = 0
    for number, edits in enumerate(frames):
        assert type(edits) is dict
        changed_inputs = 0
        for i, value in edits.items():
            assert type(i) is int and 0 <= i < len(raw) and _scalar(value)
            changed_inputs += raw[i] != value
            raw[i] = value
        input_deltas.append(changed_inputs)
        values = raw.copy()
        for fn, parents in nodes:
            v = fn(*(values[p] for p in parents))
            assert _scalar(v)
            values.append(v)
        board = _expected(raw)
        expected = _wire(board.items())
        graph = _wire((name, values[i]) for name, i in zip(names, targets))
        sent = edits.copy()
        actual = panel.apply(sent)
        assert sent == edits and type(actual) is bytes
        sent.clear()
        assert graph == expected == actual, number
        retained.append((actual, expected))
        if boards:
            delta = sum(v != boards[-1][k] for k, v in board.items())
            changed_targets += delta
            changed_frames += bool(delta)
        boards.append(board)
    assert all(a == b for a, b in retained)
    assert direct(tuple(raw), names).apply({}) == retained[-1][1]
    return boards, input_deltas, changed_frames, changed_targets


def _boundaries(initial):
    def test_values(lo, hi):
        return (None, 0, lo - 1, lo, lo + 1, hi - 1, hi, hi + 1)

    low, high, dry, damp = initial[:4]
    frames = [{}, {4: initial[4]}]
    for t, h in product(test_values(low, high), test_values(dry, damp)):
        frames.append({4: t, 5: h})
    # Opposite excursions, quorum, a probe swap, full disconnection and recovery.
    frames.extend(({4: high + 1, 5: dry, 6: low - 1}, {6: high + 1},
                   {4: high}, {4: high + 1, 6: high}, dict.fromkeys(range(4, 24)),
                   {4: 0}, dict(enumerate(initial[:24])), {}))
    # Give each measurement a unique pattern of missing values. Even normally
    # quiet probes will reveal swapped dependencies in the label targets.
    readings = [i for i in range(len(initial)) if i % 24 >= 4]
    for bit in range(len(initial).bit_length()):
        frames.append({i: None if i & (1 << bit) else initial[i] for i in readings})
    frames.append({i: initial[i] for i in readings})
    # Collapse each band onto each endpoint, one room at a time. This exercises
    # all four editable limits even where the generated trace keeps them fixed.
    for base in range(0, len(initial), 24):
        limits = dict(enumerate(initial[base:base + 4], base))
        for j in range(4):
            edits = limits.copy()
            edits[base + j] = limits[base + (j ^ 1)]
            frames.append(edits)
        frames.append(limits)
    return frames


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for seed in (1, 2):
        spec = case(seed)
        _structure(*spec)
        initial, nodes, targets, names, frames = spec
        repeat = case(seed)
        assert initial == repeat[0] and spec[2:] == repeat[2:]
        assert [p for _, p in nodes] == [p for _, p in repeat[1]]
        boards, deltas, changes, outputs = _replay(*spec)
        assert boards[0] == boards[-1] and boards[0]["site/affected-probes"] == 0
        assert sum(b["site/offline-rooms"] == b["site/alarm-rooms"] == 1 for b in boards) == 9
        changes_to_limits = [i for i, f in enumerate(frames) if any(k % 24 < 4 for k in f)]
        assert len(changes_to_limits) == 2
        for i in changes_to_limits:
            assert len(frames[i]) == 1
            key = "site/affected-probes"
            assert abs(boards[i][key] - boards[i - 1][key]) == 2
        assert any(b["site/watch-rooms"] for b in boards)
        assert any("hot/RH?" in b.values() for b in boards)
        assert any("cold/dry" in b.values() for b in boards)
        assert all(deltas[1:]) and sum(deltas) > 5000
        assert 0 < changes < len(frames) // 3
        assert outputs * 100 < (len(frames) - 1) * len(targets)
        # A different naming scheme must still produce canonical row order.
        renamed = direct(initial, names[::-1])
        assert renamed.apply({}) == _wire(zip(names[::-1], (boards[0][n] for n in names)))
        extra = _boundaries(initial)
        _replay(*spec[:4], extra)
        print(f"seed {seed} passed {len(frames)} frames and {len(extra)} edge cases, "
              f"{sum(map(len, frames))} writes, {sum(deltas)} input changes, "
              f"{changes} changed boards, {outputs} changed fields")


if __name__ == "__main__":
    main()
