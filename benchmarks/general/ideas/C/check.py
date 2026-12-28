"""Independent score expansion, graph enumeration and boundary checks."""

from itertools import product
from random import Random

from experiment import Meter, _emit, border, direct, dispatch, jump, stock


def expanded(step, start, n):
    """A displacement contributes to every weight strictly to its right."""
    q, x, y, z = start
    rows, controls = [], [q]
    for _ in range(n):
        q, d, w, cost, piece = step(q)
        controls.append(q)
        rows.append((d, w, cost, piece))
    suffix = 0
    for d, w, cost, _ in reversed(rows):
        z += cost + d * suffix
        suffix += w
    state = q, x + sum(row[0] for row in rows), y + suffix, z + x * suffix
    return (state, b"".join(row[3] for row in rows)), controls


def verify(step, state, n, budget):
    expected, controls = expanded(step, state, n)
    assert direct(step, state, n) == expected
    counted = Meter(step)
    info = {"old": 1}
    actual = jump(counted, state, n, budget=budget, report=info)
    assert actual == expected and type(actual[1]) is bytes
    assert "old" not in info
    if n < 8 or budget <= 0:
        assert info == {} and counted.calls == n
        return

    limit = min(n // 2, budget)
    for i in range(1, limit + 1):
        if controls[i] in controls[:i]:
            j = controls.index(controls[i])
            assert counted.calls == i
            assert info["checks"] == info["lookups"] == i + 1
            assert info["entries"] == info["snapshots"] == i
            assert info["period"] == i - j
            assert (info["copies"], info["tail"]) == divmod(n - j, i - j)
            break
    else:
        assert counted.calls == n and "period" not in info
        assert info["checks"] == info["lookups"] == info["entries"] == limit + 1
        assert info["snapshots"] == limit


def graphs():
    ran = 0
    labels = ((-3, 2, -1, b""), (4, -7, 0, b"\0\xff"),
              (0, 6, 9, b"X"), (2, 0, -6, b"YZ"))
    for size in range(1, 5):
        for edges in product(range(size), repeat=size):
            def move(q):
                return (edges[q], *labels[q])

            for start in range(size):
                for n in (8, 9, 13, 16):
                    verify(move, (start, -7, 12, -3), n, 64)
                    ran += 1
    return ran


def random_runs():
    for seed in (1, 2):
        r = Random(seed)
        for _ in range(80):
            size = r.randrange(1, 50)
            rows = [(r.randrange(size), r.randrange(-50, 51), r.randrange(-10, 11),
                     r.randrange(-10**12, 10**12), r.randbytes(r.randrange(5)))
                    for _ in range(size)]
            verify(rows.__getitem__, (0, 2**70, -5, 11), r.randrange(210),
                   r.choice((-1, 0, 1, 2, 4, 8, 64)))


def boundaries():
    def orbit(q):
        return (q + 1) % 64, -2, 3, 5, b"A" if q == 0 else b""

    for n, calls in ((127, 127), (128, 64), (129, 64)):
        probe = Meter(orbit)
        answer = jump(probe, (0, 7, -4, 20), n)
        assert probe.calls == calls
        assert answer == ((n % 64, 7 - 2*n, -4 + 3*n, 20 + 26*n - 3*n*(n - 1)),
                          b"A" * ((n + 63) // 64))
    for budget in (-50, 0, 1, 3):
        for n in range(10):
            verify(orbit, (0, 7, -4, 20), n, budget)

    def silent(q):
        return 1, -2, 3, 5, b"H" if q == 0 else b""

    n = 10**25 + 1
    probe = Meter(silent)
    answer = jump(probe, (0, 7, -4, 20), n)
    assert probe.calls == 2
    assert answer == ((1, 7 - 2*n, -4 + 3*n, 20 + 26*n - 3*n*(n - 1)), b"H")


def outputs():
    # Test partial periods on both sides of every small block boundary.
    for head in (b"", b"!", b"\xff\x00"):
        for tile in (b"", b"X", b"\0XY\0", bytes(range(12))):
            for take in range(len(tile) + 1):
                for k in (2, 3, 7, 8, 9, 15, 16, 17, 63, 64, 65, 129):
                    data, scratch, parts = _emit(bytearray(head + tile), len(head),
                                                 len(head) + take, k)
                    assert data == head + tile*k + tile[:take]
                    assert 0 <= parts <= 10
                    if not tile or (not head and take == 0):
                        assert (scratch, parts) == (len(tile), 0)
                    else:
                        block = len(tile) * ((k + 7) // 8)
                        repeated = len(data) - len(head)
                        assert parts == 1 + (repeated + block - 1) // block
                        assert scratch == (0 if k <= 8 else block)

    examples = (
        (stock, (0, 120, 0, 0), 3653, (6, 3781, 3653, 7235061), b""),
        (border, (0, 0, 0, 0), 4096, (0, 5120, 1024, 2619904), b"h3v2h2v-1"*1024),
        (dispatch, (-1, 0, 0, 0), 1003, (2, 3018, 1807, 2735608), b"S" + b"ABAAC"*200 + b"AB"),
    )
    for step, start, n, end, payload in examples:
        assert jump(step, start, n) == direct(step, start, n) == (end, payload)


def controls():
    # Values equal under Python comparison can still cause different actions.
    def change(q):
        return True, 0, 0, int(type(q) is bool), b""

    result, data = jump(change, (1, 0, 0, 0), 8)
    assert result[0] is True and result[3] == 7 and data == b""

    def mixed(q):
        return (b"a" if type(q) is str else "a"), 1, 2, -3, b"."

    probe = Meter(mixed)
    assert jump(probe, ("a", 0, 0, 0), 15) == direct(mixed, ("a", 0, 0, 0), 15)
    assert probe.calls == 15

    def unhashable(q):
        return [q[0] + 1], 0, 0, 0, b"a"

    assert jump(unhashable, ([0], 0, 0, 0), 12) == (([12], 0, 0, 0), b"a" * 12)
    for left, right in ((-1, -2), ("a", "b"), (b"a", b"b")):
        def alternate(q):
            return (right, 3, 1, 0, b"") if q == left else (left, 2, -4, 1, b"\0")

        verify(alternate, (left, 12, 1, -17), 37, 64)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    runs = graphs()
    random_runs()
    boundaries()
    controls()
    outputs()
    print(f"Passed {runs} graph runs, 160 random runs, exact jumps and fallback checks.")
