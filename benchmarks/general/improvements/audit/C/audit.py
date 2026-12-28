"""Differential checks and a bounded phase test for rotating frame masks."""

from importlib.util import module_from_spec, spec_from_file_location
from math import gcd
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return (len(actual) == len(expected) and
                all(exact(a, b) for a, b in zip(actual, expected)))
    return actual == expected


def verify(label, job, actual, expected):
    if not exact(actual, expected):
        raise AssertionError((label, job, "actual", actual, "expected", expected))


def round_delta(delta, i, n):
    whole, rem = divmod(abs(delta) * i, n)
    distance = whole + (2 * rem >= n)
    return -distance if delta < 0 else distance


def trace(points):
    """Compute each pixel directly and accumulate the area along unit edges."""
    x, y = points[0]
    area = 0
    path = bytearray()
    for u, v in points[1:]:
        left, bottom = x, y
        dx, dy = u - x, v - y
        n = max(abs(dx), abs(dy))
        for t in range(1, n + 1):
            a = left + round_delta(dx, t, n)
            b = bottom + round_delta(dy, t, n)
            path.append(4 + a - x + 3 * (b - y))
            area += x * b - y * a
            x, y = a, b
    return bytes(path), area + x * points[0][1] - y * points[0][0]


def group_lengths(files):
    answer = []
    for rows, groups in files:
        offsets = [j * rows // groups for j in range(groups + 1)]
        encoded = bytearray()
        for left, right in zip(offsets, offsets[1:]):
            value = right - left
            width = max(1, (value.bit_length() + 6) // 7)
            for pos in range(width):
                digit = (value >> (7 * pos)) & 127
                encoded.append(digit + 128 * (pos + 1 < width))
        answer.append((bytes(encoded), sum(offsets)))
    return tuple(answer)


def frame_reference(job):
    """Read the cumulative count at each endpoint, independently of the gaps."""
    n, b, a, h, channels, lane, first = job
    mask = bytearray(n)
    positions = []
    for i in range(n):
        if (h + (i + 1) * a) // b > (h + i * a) // b:
            mask[i] = 1 + (lane + i) % channels
            positions.append(first + i)
    cursor = first + n, (h + n * a) % b, (lane + n) % channels
    return bytes(mask), cursor, len(positions), sum(positions)


def phase_tiles(job):
    """Try at most four templates. Return None if the proof runs out."""
    n, b, a, h, channels, lane, first = job
    best = None
    probes = 0
    for width in range(channels, min(64, n // 4) + 1, channels):
        probes += 1
        delta = width * a % b
        if 2 * delta > b:
            delta -= b
        if best is None or abs(delta) < best[0]:
            best = abs(delta), width, delta
        if delta == 0:
            break
    if best is None:
        return None, (probes, 0, ())

    _, width, delta = best
    pieces = []
    pos = count = total = examined = 0
    while pos < n and len(pieces) < 4:
        length = min(n - pos, width)
        examined += length
        tile = bytearray(length)
        p = smallest = largest = h
        hits = local = 0
        # Include the entrance and exit among the observed prefix residues.
        for i in range(length):
            p += a
            if p >= b:
                p -= b
                tile[i] = (lane + i) % channels + 1
                local += i
                hits += 1
            if p < smallest:
                smallest = p
            if p > largest:
                largest = p
        copies = (n - pos) // length
        if delta > 0:
            copies = min(copies, 1 + (b - 1 - largest) // delta)
        elif delta < 0:
            copies = min(copies, 1 + smallest // -delta)

        pieces.append((bytes(tile), copies))
        count += hits * copies
        total += copies * (local + (first + pos) * hits)
        total += hits * length * copies * (copies - 1) // 2
        h += copies * (length * a - hits * b)
        pos += copies * length
    stats = probes, examined, tuple((len(word), c) for word, c in pieces)
    if pos != n:
        # No full-sized buffer was allocated for a failed attempt.
        return None, stats
    mask = b"".join(word * copies for word, copies in pieces)
    return (mask, (first + n, h, (lane + n) % channels), count, total), stats


class Checks:
    def __init__(self, original, target):
        self.original = original
        self.target = target
        self.saved = []
        self.counts = {"outline": 0, "index": 0, "frames": 0}
        self.proved = self.abandoned = self.declined = 0

    def __call__(self, kind, data):
        payload = kind, data
        expected = {"outline": trace, "index": group_lengths,
                    "frames": frame_reference}[kind](data)
        first = self.original.direct(payload)
        second = self.target.improved(payload)
        verify("direct", payload, first, expected)
        verify("improved", payload, second, expected)
        if kind == "frames":
            built, stats = phase_tiles(data)
            if built is not None:
                verify("phase tiles", payload, built, expected)
                self.proved += 1
            elif stats[0]:
                self.abandoned += 1
            else:
                self.declined += 1
        self.saved.append((payload, first, second, expected))
        self.counts[kind] += 1
        return second

    def recheck(self):
        for payload, first, second, expected in reversed(self.saved):
            verify("retained direct", payload, first, expected)
            verify("retained improved", payload, second, expected)


def geometry(check):
    check("outline", ((0, 0),))
    check("outline", ((2, 3), (2, 3), (2, 3)))
    for x, y in ((1, 0), (1, 1), (8, 1), (7, 2), (14, 12), (16, 7),
                 (33, 31), (49, 27), (89, 55), (144, 89), (235, 47)):
        short = [(0, 0)]
        long = [(0, 0)]
        for i, (dx, dy) in enumerate(((x, y), (-y, x), (-x, -y), (y, -x),
                                      (y, x), (-x, y), (-y, -x), (x, -y))):
            u, v = short[-1]
            copies = 2 + i % 3
            short.append((u + copies * dx, v + copies * dy))
            long.extend((u + t * dx, v + t * dy) for t in range(copies + 1))
        chain = tuple(short)
        base = check("outline", chain)
        verify("subdivision", chain, check("outline", tuple(long)), base)
        translated = tuple((u + 2**125, v - 2**147) for u, v in short)
        verify("translation", chain, check("outline", translated), base)
        swapped = tuple((v, u) for u, v in short)
        expected = bytes((c % 3) * 3 + c // 3 for c in base[0]), -base[1]
        verify("reflection", chain, check("outline", swapped), expected)


def indexes(check):
    check("index", ())
    check("index", ((0, 1), (1, 7), (0, 9), (1, 7)))
    for digits in (1, 2, 3, 7, 16, 31):
        boundary = 1 << (7 * digits)
        for quotient in (boundary - 2, boundary - 1, boundary, 17 * boundary - 1):
            groups = 13
            files = tuple((groups * quotient + rem, groups)
                          for rem in (0, 1, 2, 5, 8, 11, 12))
            base = check("index", files)
            scaled = tuple((3 * r, 3 * g) for r, g in files)
            expected = tuple((word * 3, 3 * total + 3 * r * g)
                             for (word, total), (r, g) in zip(base, files))
            verify("group scaling", files, check("index", scaled), expected)


def compact(check):
    for b in range(1, 9):
        for a in range(b + 1):
            for h in range(b):
                for n in range(2 * b + 3):
                    lanes = (1, 2, 3, 6, 17, 255)[(a + h + n) % 6]
                    check("frames", (n, b, a, h, lanes, lanes - 1, 10**35 + h))


def identities(check, job, split):
    n, b, a, h, lanes, lane, first = job
    answer = check("frames", job)
    mask, cursor, count, total = answer

    start = check("frames", (split, b, a, h, lanes, lane, first))
    f2, h2, lane2 = start[1]
    end = check("frames", (n - split, b, a, h2, lanes, lane2, f2))
    merged = start[0] + end[0], end[1], start[2] + end[2], start[3] + end[3]
    verify("cursor continuation", job, merged, answer)

    factor = (1 << 191) + 1
    scale = (n, b * factor, a * factor, (h + 1) * factor - 1, lanes, lane, first)
    next_cursor = cursor[0], (cursor[1] + 1) * factor - 1, cursor[2]
    verify("phase scaling", job, check("frames", scale), (mask, next_cursor, count, total))

    flipped = n, b, b - a, b - 1 - h, lanes, lane, first
    complement = bytes(0 if c else (lane + i) % lanes + 1 for i, c in enumerate(mask))
    inverse = cursor[0], b - 1 - cursor[1], cursor[2]
    expected = complement, inverse, n - count, first * n + n * (n - 1) // 2 - total
    verify("complement", job, check("frames", flipped), expected)


def difficult(check):
    for numerator, denominator in ((1, 2), (1, 4), (2, 5), (3, 7), (5, 8), (7, 12)):
        for change in (-1, 1):
            base = denominator * 73 + change
            for phase in (0, 1, base // 2, base - 1):
                for lanes in (2, 3, 6):
                    job = base, base, numerator * 73, phase, lanes, lanes - 1, 391
                    identities(check, job, base // 2)
    # Large integer phases, lane wrap, a single hit, and many small gaps.
    for job in ((257, 257, 256, 256, 255, 254, 1000),
                (1025, 1597, 987, 51, 3, 1, 300),
                (1025, 4096, 1, 4095, 4, 3, 0),
                (900, 2**197 + 1, 2**196, 2**197, 7, 6, 2**140),
                (2048, 6765, 4181, 0, 5, 3, 0)):
        identities(check, job, job[0] // 2)


def mask_width(target, job):
    """Account for the reviewed implementation's packed lane operation."""
    n, b, a, h, lanes, _, _ = job
    k, exit_phase = divmod(h + n * a, b)
    if lanes == 1 or k <= 1 or k == n:
        return 0
    word, _ = target._window(n, b, a, h, exit_phase, k, b"\xff")
    return min(n, len(word) * (lanes // gcd(lanes, len(word))))


def examples(check):
    # A short exact period, one shifted gap, and a frequently changing pattern.
    for name, job in (
        ("fixed", (8192, 8192, 2048, 1024, 6, 5, 123)),
        ("drift", (8193, 8193, 2048, 1024, 6, 5, 123)),
        ("irregular", (2048, 6765, 4181, 0, 5, 3, 0)),
    ):
        answer = check("frames", job)
        built, (probes, examined, pieces) = phase_tiles(job)
        width = mask_width(check.target, job)
        print(name, "output", len(answer[0]), "packed width", width,
              "probes", probes, "ticks examined", examined,
              "proved", built is not None, "pieces", pieces)
        if name == "drift":
            positions = [i for i, code in enumerate(answer[0]) if code]
            expected = [3 + 4 * j + int(j >= 1024) for j in range(2048)]
            verify("one shifted gap", job, tuple(positions), tuple(expected))
            for cut in (4095, 4096, 4099, 4100, 4101):
                identities(check, job, cut)


def main(original_path, improved_path):
    check = Checks(load("original", original_path), load("candidate", improved_path))
    geometry(check)
    indexes(check)
    compact(check)
    difficult(check)
    examples(check)
    check.recheck()
    print("PASS", check.counts, "retained pairs", len(check.saved))
    print("phase tiles proved", check.proved, "abandoned", check.abandoned,
          "declined without probes", check.declined)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected trial.py and improved.py as arguments")
    main(*sys.argv[1:])
