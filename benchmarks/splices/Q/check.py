"""Independent rescans, split laws and online edit checks."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def oracle(data):
    if not data:
        return 0, None, None, 0
    high = gain = 0
    for price in reversed(data):
        if price > high:
            high = price
        elif high - price > gain:
            gain = high - price
    return len(data), min(data), high, gain


def exact(got, want):
    assert type(got) is tuple and got == want, (got, want)
    assert all(type(x) is type(y) for x, y in zip(got, want))


def split(a, b, c, want, measure=scan, join=merge):
    x, y, z = measure(a), measure(b), measure(c)
    exact(join(join(x, y), z), want)
    exact(join(x, join(y, z)), want)


def laws():
    for n in range(6):
        for prices in product((0, 1, 128, 255), repeat=n):
            raw = bytes(prices)
            want = oracle(raw)
            exact(scan(raw), want)
            for i in range(n + 1):
                for j in range(i, n + 1):
                    split(raw[:i], raw[i:j], raw[j:], want)


def replay(raw, edits, measure=scan, join=merge):
    tape = special(raw, measure, join)
    other = special(raw, measure, join)
    initial = oracle(raw)
    exact(measure(raw), initial)
    exact(tape.value(), initial)
    exact(tape.value(), initial)
    saved = [(tape.value(), initial)]
    total = largest = len(raw)
    kinds = set()
    for i, j, part in edits:
        assert type(i) is int and type(j) is int and 0 <= i <= j <= len(raw)
        assert type(part) is bytes and len(part) <= 512 * 1024
        kinds.add((i != j, bool(part)))
        a, c = raw[:i], raw[j:]
        raw = a + part + c
        want = oracle(raw)
        exact(measure(raw), want)
        split(a, part, c, want, measure, join)
        reply = tape.replace(i, j, part)
        exact(reply, want)
        exact(tape.value(), want)
        exact(tape.value(), want)
        saved.append((reply, want))
        exact(other.value(), initial)
        total += len(raw)
        largest = max(largest, len(raw))
    exact(other.replace(0, initial[0], b""), oracle(b""))
    exact(tape.value(), saved[-1][1])
    for reply, want in saved:
        exact(reply, want)
    below = sum(gain < high - low for _, (n, low, high, gain) in saved if n)
    return total, largest, kinds, below


def stress(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def block(n):
        return bytes(draw(256) for _ in range(n))

    stairs = b"".join(bytes([x]) * 8 for x in reversed(range(256)))
    edits = [(0, 0, b""), (1024, 1024, b"\x10\xe0"), (1024, 1026, b"")]
    n = len(stairs)
    for step in range(96):
        if step % 24 == 0:
            i, j, data = 0, n, b""
        elif step % 24 == 1:
            i, j, data = 0, n, block(2047 + step // 24)
        else:
            i = draw(n + 1)
            j = i + draw(min(n - i, 128) + 1)
            data = block(draw(160))
        edits.append((i, j, data))
        n += len(data) - (j - i)
    replay(stairs, edits)


def main():
    laws()
    # Prefix-to-insert, deleted winner, insert-to-suffix and an internal rise.
    for padding in (0, 2048):
        tape = b"\x09" * padding + bytes([9, 4, 6, 1]) + b"\x01" * padding
        pos = padding + 2
        replay(tape, [
            (pos, pos, b"\x08"), (pos, pos + 1, b""), (pos, pos, b"\x02"),
            (pos, pos + 1, b"\x02\x08"), (pos, pos + 2, b"\x02\x08"),
            (0, len(tape) + 2, b""),
        ])
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and list(samples) == ["tick-tape"]
        data, measure, join, changes = samples["tick-tape"]
        again, _, _, repeated = cases(seed)["tick-tape"]
        assert type(data) is bytes and data == again and changes == repeated
        assert type(changes) is list and 48 <= len(changes) <= 128
        assert all(type(edit) is tuple for edit in changes)
        total, largest, kinds, below = replay(data, changes, measure, join)
        assert 2**20 <= total <= 2**21 and largest <= 512 * 1024
        assert {(False, True), (True, False), (True, True)} <= kinds
        stress(seed)
        print(f"seed {seed} | {len(changes)} splices | {total} bytes | "
              f"longest tape {largest} | {below} gains below full range")


if __name__ == "__main__":
    main()
