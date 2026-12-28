"""Audit conjunction updates and bound overlapping successful substring searches."""

from bisect import bisect_left
from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate, product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(line, word):
    return any(line[i:i + len(word)] == word for i in range(len(line) - len(word) + 1))


def reference(job):
    """Rebuild the union of all rejected positions, without bucket state."""
    kind, rows, initial, edits = job
    rules = list(initial)
    answers = []
    for t in range(len(edits) + 1):
        if t:
            k, value = edits[t - 1]
            rules[k] = value
        denied = set()
        for j, rule in enumerate(rules):
            if kind == "machines":
                # Adding masks without a shared bit equals taking their union.
                denied.update(i for i, row in enumerate(rows)
                              if row[j] + rule != (row[j] | rule))
            elif kind == "exclude":
                denied.update(i for i, line in enumerate(rows) if literal(line, rule))
            elif kind == "delivery":
                x, y, radius2 = rule
                denied.update(i for i, (a, b) in enumerate(rows)
                              if (a - x) ** 2 + (b - y) ** 2 > radius2)
            else:
                raise ValueError(kind)
        answers.append(bytes(int(i not in denied) for i in range(len(rows))))
    return tuple(answers)


def bounded_search(lines, buffer, ends, word):
    """A replacement for the packed final test when the candidate set is fixed.

    The returned count sums lengths of successful packed hits, including
    false hits across line boundaries. It excludes the separate line scan.
    """
    size = len(word)
    count = len(lines)
    keep = bytearray([1]) * count
    if not size:
        return bytes(count), 0
    if size > len(buffer):
        return bytes(keep), 0

    remaining = min(count // count.bit_length(), len(buffer) // size)
    first = start = hit_bytes = 0
    while remaining:
        found = buffer.find(word, start)
        if found < 0:
            return bytes(keep), hit_bytes
        remaining -= 1
        hit_bytes += size
        index = bisect_left(ends, found + 1, first)
        start = ends[index]
        if found + size <= start:
            keep[index] = 0
        first = index + 1
    for i in range(first, count):
        if word in lines[i]:
            keep[i] = 0
    return bytes(keep), hit_bytes


def defer_switch(job, restart):
    """Demonstrate the switch boundary for initially universal disks."""
    kind, rows, initial, edits = job
    xs, ys = zip(*rows)
    corners = tuple(product((min(xs), max(xs)), (min(ys), max(ys))))
    if not all((x - a)**2 + (y - b)**2 <= limit
               for a, b, limit in initial for x, y in corners):
        raise ValueError("This demonstration requires initial box coverage")
    rules = list(initial)
    exceptions = [()] * len(rules)
    counts = [0] * len(rows)
    frames = [bytes([1]) * len(rows)]
    total = tests = 0
    for t, (k, value) in enumerate(edits):
        if rules[k] == value:
            frames.append(frames[-1])
            continue
        rules[k] = value
        if total > len(rows):
            # Reuse the next effective edit as the new initial state.
            suffix = restart((kind, rows, tuple(rules), edits[t+1:]))
            return tuple(frames) + suffix, tests, True
        a, b, limit = value
        lost = [i for i, (x, y) in enumerate(rows)
                if (x - a)**2 + (y - b)**2 > limit]
        tests += len(rows)
        total += len(lost) - len(exceptions[k])
        for i in exceptions[k]:
            counts[i] -= 1
        for i in lost:
            counts[i] += 1
        exceptions[k] = lost
        frames.append(bytes(n == 0 for n in counts))
    return tuple(frames), tests, False


def check(label, received, expected, job):
    if (type(received) is not tuple or len(received) != len(expected)
            or any(type(frame) is not bytes or frame != target
                   for frame, target in zip(received, expected))):
        raise AssertionError((label, job, received, expected))


def machine_jobs():
    # All three-step edit sequences include redundant writes, stage moves
    # and returning to a previous condition after a hidden change.
    rows = tuple(product((0, 1), repeat=3)) + ((1, 0, 1),)
    actions = tuple(product(range(3), (0, 1)))
    for initial in product((0, 1), repeat=3):
        for edits in product(actions, repeat=3):
            yield "machines", rows, initial, edits


def delivery_jobs():
    # The four corners lie exactly on the boundary of the first disk.
    points = ((-2, -2), (0, 0), (0, -2), (-2, 0), (-1, -1), (-1, -1))
    disks = ((-1, -1, 2), (-1, -1, 0), (0, 0, 4), (5, 5, 0))
    actions = tuple(product(range(2), disks))
    for initial in product(disks, repeat=2):
        for edits in product(actions, repeat=2):
            yield "delivery", points, initial, edits


def snippets():
    words = tuple(bytes(chars) for n in range(5) for chars in product((0, 255), repeat=n))
    edits = ((0, b"y"),) + tuple((0, word) for word in words)
    for a, b, c in product(words[:7], repeat=3):
        # Repeated empty ends, boundary hits and overlapping starts.
        lines = (a, b, c, b"", c, a, b, a, c)
        yield "exclude", lines, (b"x",), edits


def adverse(n):
    # One genuine match rules out a shortcut based on the longest line.
    short = b"a" * 8
    long_line = short * (n // 2)
    lines = (short,) * n + (long_line,)
    return "exclude", lines, (b"x",), ((0, b"y"), (0, long_line))


def last_change(n, m):
    # Every original disk contains the interval and touches the right end.
    # Both replacements miss the whole interval, including both endpoints.
    points = tuple((i, 0) for i in range(n))
    disks = tuple((0, j, (n - 1)**2 + j**2) for j in range(m))
    edits = ((m - 2, (0, 2, 1)), (m - 1, (n - 1, 2, 1)))
    return "delivery", points, disks, edits


def limits():
    for kind in ("machines", "exclude", "delivery"):
        yield kind, (), (), ()
    yield "machines", ((), (), ()), (), ()
    yield "delivery", ((0, 0),), (), ()
    yield "exclude", (b"", b"test"), (), ()
    yield "exclude", (), (b"",), ((0, b"x"),)
    yield "machines", (), (1,), ((0, 0),)
    yield "delivery", (), ((0, 0, 0),), ((0, (2, 2, 1)),)
    yield "exclude", (b"\xff",), (b"x",), ((0, b""), (0, b"\xff"), (0, b"x"))
    # Switch stages with a candidate order different from the source order.
    yield ("exclude", (b"cb", b"a", b"", b"ab", b"ba", b"ab"), (b"a", b"z"),
           ((0, b"y"), (0, b"abc"), (1, b"b"), (0, b"a"), (1, b""),
            (1, b"c"), (1, b"ca"), (0, b"d"), (0, b"")))
    high = 1 << 2500
    yield ("machines", ((high, 0), (0, 4), (high | 2, 4), (2, 0)), (1, 0),
           ((0, high), (0, high | 8), (0, 0), (1, 4), (1, 5), (0, 2), (1, 0)))
    # A single-axis box and large coordinates. Go from R to 2R exceptions
    # without a visible change, then expose rows after changing stages.
    big = 1 << 100
    line = tuple((big, -big + i) for i in range(-3, 4))
    all_in, none, some = (big, -big, 9), (big + 1, -big, 0), (big, -big, 4)
    yield ("delivery", line, (all_in,) * 3,
           ((0, none), (1, none), (0, some), (1, all_in), (0, all_in),
            (2, some), (2, all_in), (2, none), (2, none)))
    # Reject the dense representation while constructing initial columns.
    yield "delivery", line, (all_in, none, none, all_in), ((2, all_in), (1, some))


def tails():
    # Only equal replacements versus a later effective edit. Restoring
    # both conditions reveals every row.
    kind, points, rules, edits = last_change(7, 12)
    idle = edits + (edits[-1], edits[0], edits[-1])
    yield (kind, points, rules, idle), False
    yield (kind, points, rules, idle + ((10, rules[10]), (11, rules[11]))), True


def main(original_path, improved_path):
    direct = load("original", original_path).direct
    improved = load("proposal", improved_path).improved
    saved = []

    def compare(job, probe=False):
        expected = reference(job)
        for func in (direct, improved):
            result = func(job)
            check(func.__name__, result, expected, job)
            saved.append((func.__name__, result, expected, job))
        if not probe:
            return expected
        _, lines, initial, changes = job
        buffer = b"".join(lines)
        ends = tuple(accumulate(map(len, lines)))
        replies = []
        for word in initial + tuple(value for _, value in changes):
            result, hit_bytes = bounded_search(lines, buffer, ends, word)
            if hit_bytes > len(buffer):
                raise AssertionError(("hit budget", job))
            replies.append(result)
        check("bounded search", tuple(replies), expected, job)
        return hit_bytes

    for generate in (machine_jobs, delivery_jobs, snippets, limits):
        number = 0
        for job in generate():
            compare(job, generate is snippets)
            number += 1
        print(generate.__name__, number)

    print("points, disks, deferred point tests for two edits, extra tests on empty suffix")
    for n, m in ((8, 4), (32, 32), (64, 128), (128, 256)):
        job = last_change(n, m)
        expected = compare(job)
        check("last edit construction", expected, (bytes([1]) * n, bytes(n), bytes(n)), job)
        delayed, tests, restarted = defer_switch(job, direct)
        check("deferred conversion", delayed, expected, job)
        if restarted or tests != 2 * n:
            raise AssertionError(("unused conversion", job))
        # Two global misses force two full point scans. Crossing the count
        # threshold then tests m-2 full disks and one rejection for each row.
        print(n, m, tests, n * (m - 1))

    for job, needed in tails():
        delayed, _, restarted = defer_switch(job, direct)
        check("deferred tail", delayed, compare(job), job)
        if restarted != needed:
            raise AssertionError(("unexpected restart", job))

    print("short lines, packed bytes, word length, proposed hits, proposed hit bytes, bounded hit bytes")
    for n in (32, 128, 512, 2048):
        job = adverse(n)
        bounded = compare(job, True)
        _, lines, _, edits = job
        width = len(edits[-1][1])
        count = len(lines)
        attempts = count // count.bit_length()
        # Each of these initial searches succeeds at its start position,
        # straddles the first line and leaves the start of the next line.
        if not (attempts < n and width > len(lines[0])):
            raise AssertionError("invalid overlap family")
        print(n, sum(map(len, lines)), width, attempts, attempts * width, bounded)

    for name, result, expected, job in saved:
        check("retained " + name, result, expected, job)
    print("Passed", len(saved) // 2, "jobs and", len(saved), "retained replies.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Pass the original module followed by the proposed module.")
    main(*sys.argv[1:])
