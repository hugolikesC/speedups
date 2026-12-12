"""Compare all replies to the prescribed JSON and reconcile the line costs."""
from fractions import Fraction
import json
from random import getstate

from stream import _cost, cases


def reference(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def valid(value):
    return (value is None or (type(value) is int and -(10**18) <= value <= 10**18)
            or (type(value) is str and len(value) <= 2048))


def check_line(row, rates):
    code, discount, fee, total, price, count, units, subtotal = row
    assert type(code) is str and len(code) == 3 and all("A" <= c <= "Z" for c in code)
    assert type(count) is int and count >= 0 and type(units) is int and units > 0
    assert all(v is None or (type(v) is int and v >= 0) for v in row[1:])
    if count == 0:
        assert (discount, fee, total, subtotal) == (None, 0, 0, 0)
    elif price is None:
        assert (discount, fee, total, subtotal) == (None, None, None, None)
    else:
        assert subtotal == count * price
        if count < 10:
            assert discount is None
        else:
            possible = {bp for bp in rates if discount == int(
                Fraction(subtotal * bp, 10_000) + Fraction(1, 2))}
            assert possible
            rates.intersection_update(possible)
        net = subtotal - (discount or 0)
        if net >= 40_000:
            assert fee == 0
        assert total == (None if fee is None else net + fee)


def compare(names, frames, factory):
    expected = [reference(names, v) for v in frames]
    keep = []
    forward, reverse = factory(names), factory(names)
    for i, values in enumerate(frames):
        first = forward.encode(values)
        other = reverse.encode(frames[-1 - i])
        assert type(first) is bytes and first == expected[i]
        assert type(other) is bytes and other == expected[-1 - i]
        keep.append(first)
    assert keep == expected
    return sum(map(len, expected))


def replay(sample):
    assert type(sample) is tuple and len(sample) == 3
    names, frames, factory = sample
    assert type(names) is tuple and len(names) == len(set(names)) and callable(factory)
    assert type(frames) is list and 40 <= len(frames) <= 200
    assert 4 <= len(names) <= 800 and 1000 <= len(names) * len(frames) <= 30_000
    assert all(type(k) is str and valid(k) for k in names)
    assert tuple(sorted(names)) == names and len(names) % 8 == 0
    columns = ("currency", "discount_cents", "freight_cents", "line_cents",
               "pack_cents", "pack_count", "pack_units", "subtotal_cents")
    assert tuple(k.split("/")[-1] for k in names) == columns * (len(names) // 8)
    rates = [set(range(50, 401, 50)) for _ in range(len(names) // 8)]
    for t, values in enumerate(frames):
        assert type(values) is tuple and len(values) == len(names)
        assert all(map(valid, values))
        if len(names) == 8:
            assert values[0] == ("USD", "CAD", "EUR")[t % 3]
            check_line(values, {(250, 400, 500)[t % 3]})
        else:
            for j, eligible in enumerate(rates):
                check_line(values[8 * j:8 * j + 8], eligible)
            if t % 8 == 7:
                assert values == frames[t - 1]
    byte_count = compare(names, frames, factory)
    assert byte_count < 4 * 1024 * 1024
    print(len(names), "labels,", len(frames), "frames,", byte_count, "bytes")
    changes = [{i for i, (a, b) in enumerate(zip(before, after)) if a != b}
               for before, after in zip(frames, frames[1:])]
    if len(names) == 8:
        assert all(changes)
        print(sum(len(indices) >= 7 for indices in changes), "updates changed 7 or 8 fields")
    else:
        lines = [len({i // 8 for i in indices}) for indices in changes]
        print(sum(n <= 1 for n in lines), "updates changed at most one line, peak", max(lines))


def boundaries(factory):
    # A surrogate pair and a supplementary character escape alike. Compare
    # the bytes directly so a dictionary conversion cannot hide lost pairs.
    labels = tuple(sorted(("\x00", "x,None]", "%s", 'quoted"\\\n', "é", "\ud800",
                           "\ud83d\udcb0", "\U0001f4b0")))
    money = (0, -1, 10**18, -(10**18), 987654321)
    rows = []
    for mask in range(32):
        a, b, c, d, e = (None if mask & (1 << i) else v for i, v in enumerate(money))
        rows.append(("XTS", a, b, c, d, 0, 10**18, e))
    compare(labels, rows, factory)
    compare(labels[::-1], [row[::-1] for row in rows], factory)
    compare(("A" * 2048,) + tuple("BCDEFGH"), rows, factory)

    # Partial final section, reordering, one-slot edits, reversion and repeats.
    names = tuple(f"{j:02d}/{k}" for j in range(9) for k in labels)
    initial = sum(rows[:9], ())
    updates = [initial]
    for i, value in enumerate(initial):
        changed = "ZZZ" if i % 8 == 0 else 17 if value is None else value + 1
        if changed == 10**18 + 1:
            changed = 1
        new = initial[:i] + (changed,) + initial[i + 1:]
        updates.extend((new, tuple(list(new)), initial))
    compare(names, updates, factory)
    order = tuple(range(1, len(names), 2)) + tuple(range(0, len(names), 2))
    compare(tuple(names[i] for i in order), [tuple(v[i] for i in order) for v in updates], factory)


def cost_boundaries():
    # A 1.5-cent discount, a waived pending fee, a missing fee, a zero order.
    assert _cost("USD", 3, 10, 6, 500, 100) == ("USD", 2, 100, 128, 3, 10, 6, 30)
    assert _cost("EUR", 40_000, 1, 6, 250, None)[1:4] == (None, 0, 40_000)
    assert _cost("CAD", 39_999, 1, 6, 250, None)[1:4] == (None, None, None)
    assert _cost("USD", None, 0, 6, 500, None) == ("USD", None, 0, 0, None, 0, 6, 0)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    state = getstate()
    streams = {seed: cases(seed) for seed in (1, 2)}
    for seed, samples in streams.items():
        assert type(samples) is dict and list(samples) == ["j-supplier-bids", "j-replenishment"]
        for name, sample in samples.items():
            assert sample[1] != streams[3 - seed][name][1]
            print(seed, name, end=" ")
            replay(sample)
        assert samples == cases(seed)
    cost_boundaries()
    boundaries(streams[1]["j-supplier-bids"][2])
    assert getstate() == state
    print("All cost, JSON, boundary and retained-output checks passed.")


if __name__ == "__main__":
    main()
