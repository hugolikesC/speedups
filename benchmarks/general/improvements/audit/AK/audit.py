"""Differential checks of queued range summaries and a shared scan budget."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


FULL = (1 << 128) - 1


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(kind, rows, a, b):
    if a == b:
        return None
    if kind == "audio":
        squares = [x ** 2 for x in rows[a:b]]
        return max(abs(min(rows[a:b])), abs(max(rows[a:b]))), sum(squares)
    if kind == "jobs":
        # Every release forces at least the duration of its entire suffix.
        duration = finish = 0
        for length, release in reversed(rows[a:b]):
            duration += length
            finish = max(finish, release + duration)
        return duration, max(finish, duration)
    covered = ink = 0
    for mask, bits in rows[a:b]:
        ink = (ink & (FULL ^ mask)) | (bits & mask)
        covered |= mask
    return covered, ink


def pooled(rows, spans, fallback):
    """Share a single row budget. Keep finished replies on exhaustion."""
    budget = max((b for a, b in spans), default=0) - min((a for a, b in spans), default=0)
    answers = []
    reads = 0
    for k, (a, b) in enumerate(spans):
        if a == b:
            answers.append(None)
            continue
        seen = ink = 0
        for i in range(b - 1, a - 1, -1):
            if reads == budget:
                tail = fallback(("paint", rows, spans[k:]))
                return tuple(answers) + tail, reads, len(tail)
            mask, bits = rows[i]
            reads += 1
            ink |= (bits & mask) & ~seen
            seen |= mask
            if seen == FULL:
                break
        answers.append((seen, ink))
    return tuple(answers), reads, 0


def compare(label, answer, expected):
    if type(answer) is not tuple or len(answer) != len(expected):
        raise AssertionError((label, "invalid outer reply", len(expected)))
    for i, (got, want) in enumerate(zip(answer, expected)):
        if want is None and got is None:
            continue
        if not (type(got) is tuple and len(got) == 2 and
                type(got[0]) is type(got[1]) is int and got == want):
            raise AssertionError((label, i, got, want))


def check(kind, rows, spans):
    expected = tuple(reference(kind, rows, a, b) for a, b in spans)
    payload = kind, rows, spans
    replies = [("direct", direct(payload)), ("improved", improved(payload))]
    reads = rest = 0
    if kind == "paint":
        demo, reads, rest = pooled(rows, spans, improved)
        replies.append(("pooled", demo))
    for name, answer in replies:
        compare((len(saved), kind, name), answer, expected)
    saved.append((expected, replies))
    return expected, reads, rest


def exhaustive():
    kinds = (
        ("audio", (-7, 0, 7)),
        ("jobs", ((0, -6), (0, 5), (2, -1), (3, 8))),
        ("paint", ((0, FULL), (5, 3), (6, 4), (FULL, 7))),
    )
    for kind, alphabet in kinds:
        check(kind, (), ())
        for n in range(5):
            spans = tuple((a, b) for b in range(n, -1, -1) for a in range(b + 1))
            for rows in product(alphabet, repeat=n):
                check(kind, rows, spans + spans[:2])


def patterns(n):
    yield "audio", tuple(i if i % 2 else -i for i in range(n))
    yield "jobs", tuple((i % 5, (37 * i) % 211 - 31) for i in range(n))
    yield "paint", tuple((7 << (i % 27), (i * 1439) & FULL) for i in range(n))


def boundaries():
    # Nonzero origin. Exercise both sides of a doubling threshold and
    # both possible unaligned edges in the upper level of the table.
    for m in (31, 32, 127, 128):
        s = 1 << (m.bit_length().bit_length() - 1)
        lengths = (1, s - 1, s, s + 1, 2*s - 1, 2*s, 2*s + 1, m - 2, m)
        spans = tuple((2 + 3*i, 2 + 3*(i + length))
                      for length in lengths for i in range(m - length + 1))
        for kind, rows in patterns(3*m + 5):
            check(kind, rows, spans[::-1] + spans[:2])

    # Partial tiles with a clipped end, a common boundary and identical spans.
    ragged = ((2, 3), (168, 169)) + tuple((3 + i, 164 - i % 13) for i in range(31))
    shared = tuple((i, 80 + 2*i) for i in range(40)) + ((80, 80), (80, 95))
    for kind, rows in patterns(173):
        check(kind, rows, ragged)
        check(kind, rows, shared)
        check(kind, rows, ((2, 161),) * 7)

    huge = 1 << 521
    cuts = ((1, 4), (0, 3), (3, 4), (2, 2), (1, 4))
    check("jobs", ((0, -huge), (1, huge), (huge, -7), (0, 1)), cuts)
    check("audio", (-huge, huge - 1, huge, 0), cuts)
    check("paint", ((3, FULL), (FULL, 0), (FULL, 17), (FULL, FULL)), cuts)


def uneven_paint(m):
    n = m * m
    half = (1 << 64) - 1
    rows = [(7 << (i % 50), i * 771) for i in range(n - m)]
    rows[m + 1] = rows[m]  # One more application leaves the image unchanged.
    rows.extend((half if i % 2 else FULL ^ half, (i << 64) | (m - i)) for i in range(m))
    rows = tuple(rows)
    wide = tuple((i, n - i) for i in range(m - 1))
    before = ((0, m + 1),) + wide
    after = ((0, m + 2),) + wide
    first, r1, b1 = check("paint", rows, before)
    second, r2, b2 = check("paint", rows, after)
    third, r3, b3 = check("paint", rows, wide + after[:1])
    assert first == second and third == second[1:] + second[:1]
    assert (r1, r2, r3) == (3*m - 1, 3*m, 3*m) and b1 == b2 == b3 == 0

    # Row accesses derived from the reviewed branches. Include the first
    # full-mask test. No instrumentation or replacement of target functions.
    tile_reads = (m - 1) * m + 2
    edge_reads = 2 + 2 * (m - 2)
    rebuilt = 1 + (m + 1) + tile_reads + edge_reads
    print("paint", m, "requests, modeled row reads before/after/reordered",
          1 + r1, rebuilt, rebuilt + 2*(m - 1), "pooled", r1, r2, r3)


def empty_outlier(m):
    n = m * m
    rows = tuple((i % 3, 2*i - 5) for i in range(n))
    active = tuple((i, i + m) for i in range(m))
    normal, _, _ = check("jobs", rows, active)
    split = m // 2
    augmented = active[:split] + ((n, n),) + active[split:]
    extra, _, _ = check("jobs", rows, augmented)
    assert extra == normal[:split] + (None,) + normal[split:]
    print("jobs", m, "nonempty requests, modeled row reads without/with distant empty",
          2*m - 1, n)


if __name__ == "__main__":
    _, original_path, improved_path = sys.argv
    direct = load("trial", original_path).direct
    improved = load("candidate", improved_path).improved
    saved = []
    exhaustive()
    boundaries()
    for size in (32, 64):
        uneven_paint(size)
        empty_outlier(size)
    for case, (expected, replies) in enumerate(saved):
        for name, answer in replies:
            compare(("retained", case, name), answer, expected)
    print("PASS", len(saved), "payloads,", sum(len(t) for t, _ in saved),
          "replies per submitted implementation, rechecked after all calls")
