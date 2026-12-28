"""Compare full summaries against explicit byte and dot counts."""

from random import Random

import workload


def require(test, reason):
    if not test:
        raise AssertionError(reason)


def same(got, want):
    if type(got) is not type(want):
        return False
    if type(want) is tuple:
        return len(got) == len(want) and all(same(x, y) for x, y in zip(got, want))
    return got == want


def reference(data):
    """Count each byte and each complete four-byte window at its own offset."""
    plates, paper, overprint = [], [], []
    for j in range(4):
        plates.append(sum(map(int.bit_count, data[j::4])))
        union = stack = 0
        for c, m, y, k in zip(data[j::4], data[j+1::4], data[j+2::4], data[j+3::4]):
            union += (c | m | y | k).bit_count()
            stack += (c & m & y & k).bit_count()
        paper.append(union)
        overprint.append(stack)
    return len(data), data[:3], data[-3:], tuple(plates), tuple(paper), tuple(overprint)


def verify_join(data, expected, cuts):
    for i in cuts:
        a, b = workload.scan(data[:i]), workload.scan(data[i:])
        require(same(workload.merge(a, b), expected), ("split", len(data), i))


def check_three(data, i, j, expected):
    a, b, c = map(workload.scan, (data[:i], data[i:j], data[j:]))
    left = workload.merge(workload.merge(a, b), c)
    right = workload.merge(a, workload.merge(b, c))
    require(same(left, expected) and same(right, expected), ("three", len(data), i, j))


def check_cases():
    old = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        require(type(cases) is dict and len(cases) == 1, "one job")
        label, snapshots = next(iter(cases.items()))
        require(type(label) is str and 1 <= len(label) <= 60 and label.isascii()
                and all(c.isalnum() or c in " -" for c in label), "label")
        require(type(snapshots) is tuple and 4 <= len(snapshots) <= 64, "snapshot count")
        require(all(type(s) is bytes and len(s) <= 131072 for s in snapshots), "snapshot type")
        total = sum(map(len, snapshots))
        require(80000 <= total <= 1600000, "byte budget")
        if old is not None:
            require(old[0] == label and old[1] != snapshots, "seed behavior")
        old = label, snapshots
        press = workload.special()
        saved = []
        for step, data in enumerate(snapshots):
            want = reference(data)
            require(len(repr(want)) <= 8192, "summary too large")
            require(same(workload.scan(data), want), ("scan", seed, step))
            got = press.apply(data)
            require(same(got, want), ("update", seed, step))
            saved.append((got, want))
            at = (step * 6359 + 1) % (len(data) + 1)
            verify_join(data, want, (at,))
            check_three(data, at // 2, at, want)
        other = workload.special()
        require(other is not press, "independent instances")
        for data, (earlier, want) in zip(reversed(snapshots), reversed(saved)):
            require(same(other.apply(data), want), "reverse replay")
            require(same(earlier, want), "saved result")
        require(workload.cases(seed) == cases, "input mutation or unstable generation")
        print(seed, len(snapshots), "snapshots", total, "bytes")


def small():
    # Two ink planes occupy disjoint dots. The next packet fires all four.
    example = bytes((240, 15, 0, 0, 255, 255, 255, 255))
    report = workload.scan(example)
    require(report[3] == (12, 12, 8, 8) and report[4][0] == 16 and report[5][0] == 8,
            "worked example")
    edge = [b"", b"\0", b"\xff" * 3, b"\xff" * 4, example, bytes(range(256))]
    draw = Random(1).random
    edge.extend(bytes(int(draw() * 256) for _ in range(n)) for n in range(65))
    press = workload.special()
    for data in edge:
        n = len(data)
        expected = reference(data)
        require(same(press.apply(data), expected) and same(workload.scan(data), expected),
                ("short", n))
        verify_join(data, expected, range(n + 1))
        if n <= 12:
            for i in range(n + 1):
                for j in range(i, n + 1):
                    check_three(data, i, j, expected)
        else:
            for _ in range(4):
                i, j = sorted((int(draw() * (n + 1)), int(draw() * (n + 1))))
                check_three(data, i, j, expected)


def strip_edges():
    draw = Random(2).random
    source = bytes(int(draw() * 256) for _ in range(131072))
    press = workload.special()
    saved = []
    for n in (8191, 8192, 8193, 8194, 8195, 16417, 131072):
        proof = bytearray(source[:n])
        want = reference(bytes(proof))
        cuts = (k for k in range(8188, 8197) if k <= n)
        verify_join(bytes(proof), want, cuts)
        for pos in (0, n - 1, 8189, 8190, 8191, 8192, 8193, 8194):
            if pos >= n:
                continue
            proof[pos] ^= 255
            data = bytes(proof)
            want = reference(data)
            got = press.apply(data)
            require(same(got, want) and same(press.apply(data), want), ("edit", n, pos))
            saved.append((got, want))
    require(same(press.apply(b""), reference(b"")), "clear")
    require(all(same(got, want) for got, want in saved), "retained strip results")


if __name__ == "__main__":
    small()
    strip_edges()
    check_cases()
    print("ok")
