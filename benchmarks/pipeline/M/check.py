"""Compare a full traversal, a direct route scan and an independent stop oracle."""

import json

from app import case, direct


def _scalar(value):
    return value is None or type(value) is str or (
        type(value) is int and -(10**18) <= value <= 10**18
    )


def _at_stop(state, stop):
    """Look up a stop's visits arithmetically and consider every suffix."""
    def entry(code, start, visit):
        prefix = state[start:start + visit + 1]
        if None in prefix:
            return f"{code} no service"
        delay = max(sum(prefix[j:]) for j in range(len(prefix) + 1))
        return f"{code} on time" if delay == 0 else f"{code} +{delay} min"

    note = state[stop]
    if note == "Stop closed":
        return note
    if stop < 72:
        row, col = divmod(stop, 9)
        east = entry(f"E{row + 1}", 106 + 11 * row, col + 1)
        north = entry(f"N{col + 1}", 194 + 10 * col, 8 - row)
        text = f"{east} / {north}"
    elif stop < 88:
        row, end = divmod(stop - 72, 2)
        text = entry(f"E{row + 1}", 106 + 11 * row, end * 10)
    else:
        col, end = divmod(stop - 88, 2)
        text = entry(f"N{col + 1}", 194 + 10 * col, end * 9)
    return text if note is None else f"{text} · {note}"


def _validate(initial, nodes, targets, names, frames):
    assert all(type(obj) is tuple for obj in (initial, nodes, targets, names))
    assert len(initial) == 284 and all(map(_scalar, initial))
    assert len(nodes) == 462 and len(targets) == len(names) == 106
    assert type(frames) is list and len(frames) == 112 and frames[0] == {}
    assert all(type(s) is str for s in names) and len(set(names)) == len(names)
    # Recover street names from terminal pairs to check every crossing label.
    east = [s.removesuffix(" · West") for s in names[72:88:2]]
    north = [s.removesuffix(" · South") for s in names[88::2]]
    assert names[73:88:2] == tuple(f"{s} · East" for s in east)
    assert names[89::2] == tuple(f"{s} · North" for s in north)
    assert names[:72] == tuple(f"{r} × {c}" for r in east for c in north)
    assert len(set(targets)) == len(targets)
    n = len(initial)
    assert all(type(t) is int and n <= t < n + len(nodes) for t in targets)
    required = set(targets)
    for j in reversed(range(len(nodes))):
        fn, parents = nodes[j]
        assert callable(fn) and type(parents) is tuple and n + j in required
        assert all(type(p) is int and 0 <= p < n + j for p in parents)
        required.update(parents)
    assert len(required) == n + len(nodes)


def _check(seed):
    initial, nodes, targets, names, frames = case(seed)
    _validate(initial, nodes, targets, names, frames)
    board = direct(initial, names)
    state = list(initial)
    previous = None
    retained = []
    storm_changes = []
    for index, edits in enumerate(frames):
        assert type(edits) is dict
        for slot, value in edits.items():
            assert type(slot) is int and 0 <= slot < len(initial)
            assert _scalar(value) and state[slot] != value
            state[slot] = value

        values = state.copy()
        for fn, parents in nodes:
            result = fn(*(values[p] for p in parents))
            assert _scalar(result)
            values.append(result)
        outputs = tuple(values[t] for t in targets)
        assert outputs == tuple(_at_stop(state, i) for i in range(106)), (seed, index)

        rows = sorted(zip(names, outputs))
        wire = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        expected = (wire + "\n").encode("ascii")
        supplied = edits.copy()
        actual = board.apply(supplied)
        assert type(actual) is bytes and actual == expected, (seed, index)
        assert supplied == edits
        supplied.clear()
        retained.append((actual, expected))

        if index % 8 == 3 and len(edits) == 18:
            assert None in edits.values()
            assert direct(tuple(state), names).apply({}) == expected
            storm_changes.append(sum(a != b for a, b in zip(previous, outputs)))
        previous = outputs

    assert len(storm_changes) == 4 and min(storm_changes) >= len(names) // 2
    assert sum(not frame for frame in frames) == 6
    assert all(actual == expected for actual, expected in retained)
    start, _, ids, labels, changes = case(seed)
    assert (start, ids, labels, changes) == (initial, targets, names, frames)
    print(f"seed {seed} passed {len(frames)} frames, storm changes {storm_changes}")


if __name__ == "__main__":
    for test_seed in (1, 2):
        _check(test_seed)
