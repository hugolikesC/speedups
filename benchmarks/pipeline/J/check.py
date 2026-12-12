"""Verify the full graph, independent account arithmetic and JSON bytes."""
from fractions import Fraction
from json import dumps
from math import ceil

from app import case, direct


def valid(value):
    if type(value) is int:
        return -(10**18) <= value <= 10**18
    return value is None or (type(value) is str and len(value) < 4096)


def structure(spec):
    assert type(spec) is tuple and len(spec) == 5
    initial, nodes, targets, names, frames = spec
    assert all(type(x) is tuple for x in spec[:4])
    assert type(frames) is list and frames[0] == {}
    assert (len(initial), len(nodes), len(names), len(frames)) == (180, 216, 152, 101)
    assert len(targets) == len(names) == len(set(names))
    assert all(type(key) is str for key in names)
    assert all(type(v) is int and valid(v) for v in initial)
    for edits in frames:
        assert type(edits) is dict
        for i, v in edits.items():
            assert type(i) is int and 0 <= i < len(initial)
            assert type(v) is int and valid(v)
    limit = len(initial) + len(nodes)
    assert all(type(i) is int and 0 <= i < limit for i in targets)
    used = set(targets)
    for j in reversed(range(len(nodes))):
        assert type(nodes[j]) is tuple
        fn, parents = nodes[j]
        assert callable(fn) and type(parents) is tuple
        slot = len(initial) + j
        assert all(type(i) is int and 0 <= i < slot for i in parents)
        if slot in used:
            used.update(parents)
    assert used == set(range(limit))


def reference(data):
    currencies = ("USD", "EUR", "GBP", "CAD", "AUD")
    rates = [Fraction(1)] + [Fraction(x, 1_000_000) for x in data[:4]]
    assert min(rates) > 0
    columns = dict.fromkeys(currencies, 0)
    results = {}
    cash = funding = short = 0
    for number in range(1, 17):
        start = 4 + 11 * (number - 1)
        row = data[start:start + 11]
        reserve = row[-1]
        assert reserve >= 0 and min(row[1:10:2]) >= 0
        prefix = f"branch/{number:02d}/"
        available = 0
        for currency, rate, posted, held in zip(currencies, rates, row[:10:2], row[1:10:2]):
            value = round((posted - held) * rate)
            results[prefix + currency] = value
            columns[currency] += value
            available += value
        gap = max(0, reserve - available)
        request = 10_000 * ceil(Fraction(gap, 10_000))
        warning = None
        if gap:
            short += 1
            warning = "below reserve" if available >= 0 else "overdrawn"
        results[prefix + "available"] = available
        results[prefix + "margin"] = available - reserve
        results[prefix + "funding"] = request
        results[prefix + "alert"] = warning
        cash += available
        funding += request
    assert cash == sum(columns.values())
    results.update({"company/" + k: v for k, v in columns.items()})
    results["company/available"] = cash
    results["company/funding"] = funding
    results["company/short_count"] = short
    return results


def verify(spec, report, state, edits):
    _, nodes, targets, names, _ = spec
    for key, value in edits.items():
        state[key] = value
    cells = state.copy()
    for fn, parents in nodes:
        value = fn(*(cells[i] for i in parents))
        assert valid(value)
        cells.append(value)
    rows = sorted(zip(names, (cells[i] for i in targets)))
    assert rows == sorted(reference(state).items())
    expected = (dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
                + "\n").encode("ascii")
    incoming = dict(edits)
    actual = report.apply(incoming)
    assert incoming == edits
    incoming.clear()
    assert type(actual) is bytes and actual == expected
    return actual, dict(rows)


def replay(seed):
    spec = case(seed)
    structure(spec)
    initial, nodes, _, names, frames = spec
    report = direct(initial, names)
    state = list(initial)
    wires, previous = [], {}
    widths = {1: [], 4: []}
    for step, edits in enumerate(frames):
        before = state.copy()
        wire, fields = verify(spec, report, state, edits)
        if step % 10 in (1, 4, 9):
            assert len(edits) == (1 if step % 10 == 4 else 4) and max(edits) < 4
            widths[len(edits)].append(sum(fields[k] != previous[k] for k in fields))
        if step % 10 == 5:  # Booking a held payment preserves all net positions.
            assert len(edits) == 2 and wire == wires[-1]
        if step % 10 == 7:  # Internal transfers conserve source cents.
            a, b = edits
            assert (a - b) % 11 == 0 and edits[a] + edits[b] == before[a] + before[b]
        if step and not edits:
            assert wire == wires[-1]
        wires.append(wire)
        previous = fields
    assert min(widths[1]) >= 16 and min(widths[4]) >= 64
    assert spec == case(seed)
    assert wires[0] == direct(initial, names).apply({})
    print("seed", seed, len(wires), "frames,", len(nodes) * len(wires), "formula calls")
    for quotes, changes in widths.items():
        print(f"{quotes}-rate updates changed {min(changes)} to {max(changes)} fields")


def boundaries():
    spec = case(1)
    initial, _, _, names, _ = spec
    report = direct(initial, names)
    state = list(initial)
    # At parity with reserve except for branches two, three and four.
    row = [10_000, 0] + [0, 0] * 4 + [10_000]
    data = [1_250_000] * 4 + row * 16
    data[6:14:2] = [2, 6, -2, -6]  # Nearest-even ties of both signs.
    data[15], data[17] = 9997, 2
    data[26], data[27] = 0, 1
    data[37] = 0
    tie_wire, values = verify(spec, report, state, dict(enumerate(data)))
    assert [values["branch/01/" + c] for c in ("EUR", "GBP", "CAD", "AUD")] == [2, 8, -2, -8]
    assert values["company/EUR"] == 4  # Converting the combined four cents would give five.
    assert values["company/funding"] == 40_000 and values["company/short_count"] == 3
    assert values["branch/03/alert"] == "overdrawn" and values["branch/01/alert"] is None
    # Three posted and one held must give the same two-cent net position.
    assert verify(spec, report, state, {6: 3, 7: 1})[0] == tie_wire
    assert verify(spec, report, state, {6: 2, 7: 0})[0] == tie_wire
    for rate in (1_249_999, 1_250_001):
        verify(spec, report, state, {0: rate})
    # A transfer of four euro cents preserves twelve source cents. Four
    # independent half-even ties make the reported total rise by two US cents.
    _, before = verify(spec, report, state, {0: 1_250_000, 6: 10})
    _, after = verify(spec, report, state, {6: 6, 17: 6})
    assert (before["company/EUR"], after["company/EUR"]) == (14, 16)
    # A binary float can turn this just-below-half case into a tie.
    large = 20_000_000_001
    _, values = verify(spec, report, state, {0: 1_499_999, 6: large, 17: -large})
    assert values["branch/01/EUR"] == 29_999_980_001


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    for seed in (1, 2):
        replay(seed)
    boundaries()
    print("All cash, graph and JSON checks passed.")


if __name__ == "__main__":
    main()
