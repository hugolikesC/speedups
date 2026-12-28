"""Audit fixed-position reductions and test a single-deviation shortcut."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


MAX_LEVEL = (1 << 32) - 1


def reviewed(name, path):
    # Import executes top-level code. Use only the two sources reviewed first.
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def score(tag, rows):
    if tag == "jobs":
        # Every release constrains all work from its position to the end.
        work = end = 0
        for release, duration in reversed(rows):
            work += duration
            end = max(end, release + work)
        return end
    if tag == "tank":
        low, best = MAX_LEVEL, 0
        for x in reversed(rows):
            low = min(low, x)
            best = max(best, x - low)
        return best
    if tag == "text":
        longest = current = 0
        for piece in rows:
            for c in piece:
                if c == 10:
                    longest = max(longest, current)
                    current = 0
                else:
                    current += 1
        return max(longest, current)
    raise ValueError(tag)


def reference(payload):
    tag, initial, edits = payload
    rows = list(initial)
    answers = [score(tag, rows)]
    for i, row in edits:
        rows[i] = row
        answers.append(score(tag, rows))
    return tuple(answers)


def algebra(tag):
    # Each first field projects the requested scalar. The remaining fields
    # suffice to compose two adjacent summaries in left-to-right order.
    if tag == "jobs":
        def atom(row):
            r, d = row
            return r + d, d

        def combine(a, b):
            return max(a[0] + b[1], b[0]), a[1] + b[1]

        return (0, 0), atom, combine

    if tag == "tank":
        def atom(level):
            return 0, level, level

        def combine(a, b):
            return max(a[0], b[0], a[1] - b[2]), max(a[1], b[1]), min(a[2], b[2])

        return (0, 0, 1 << 32), atom, combine

    def atom(row):
        parts = row.split(b"\n")
        return max(map(len, parts)), len(parts[0]), len(parts[-1]), len(parts) == 1

    def combine(a, b):
        return (max(a[0], b[0], a[2] + b[1]),
                a[1] + b[1] if a[3] else a[1],
                a[2] + b[2] if b[3] else b[2],
                a[3] and b[3])

    return (0, 0, 0, True), atom, combine


def isolated(payload):
    """Return answers and join counts, or decline if deviations overlap."""
    tag, baseline, edits = payload
    active = None
    for i, value in edits:
        if value == baseline[i]:
            if i == active:
                active = None
        elif active is not None and i != active:
            return None
        else:
            active = i

    empty, atom, combine = algebra(tag)
    leaves = list(map(atom, baseline))
    prefix = [empty]
    for leaf in leaves:
        prefix.append(combine(prefix[-1], leaf))
    suffix = [empty] * (len(leaves) + 1)
    for i in reversed(range(len(leaves))):
        suffix[i] = combine(leaves[i], suffix[i + 1])

    original = prefix[-1][0]
    answers = [original]
    active = None
    repairs = 0
    for i, value in edits:
        if value != baseline[i]:
            active = i
            answers.append(combine(combine(prefix[i], atom(value)), suffix[i + 1])[0])
            repairs += 2
        elif i == active:
            active = None
            answers.append(original)
        else:
            # A no-op at an unrelated position leaves the deviation in place.
            answers.append(answers[-1])
    return tuple(answers), 2 * len(leaves), repairs


def exact(actual, expected):
    return (type(actual) is tuple and actual == expected and
            all(type(x) is int for x in actual))


def exhaustive():
    alphabets = (
        ("jobs", ((0, 0), (0, 2), (2, 0), (1, 1))),
        ("text", (b"", b"x", b"\n", b"\n\xff\nb")),
        ("tank", (0, 1, MAX_LEVEL)),
    )
    for tag, alphabet in alphabets:
        changes = tuple(product(range(2), alphabet))
        for initial in product(alphabet, repeat=2):
            for edits in product(changes, repeat=2):
                yield tag, initial, edits


def lift(payload):
    # Preserve all answers while reaching the long-queue and many-site paths.
    tag, initial, edits = payload
    padding = {"jobs": (0, 0), "tank": MAX_LEVEL, "text": b"\n"}[tag]
    count = 65 if tag == "text" else 47
    extended = initial + (padding,) * count
    # Touch enough distinct positions to keep sparse compaction from undoing
    # the extension. These no-ops still require replies.
    extra = tuple((i, padding) for i in range(2, 7))
    return tag, extended, extra + edits


def limits():
    for tag in ("jobs", "text", "tank"):
        yield tag, (), ()
    big = 1 << 173
    yield "jobs", ((big, 0), (1, big)), ((1, (2 * big, 1)), (0, (0, 0)))
    yield "text", (b"\x00\r", b"", b"x"), ((0, b"\n"), (2, b"x"), (0, b"\n\n"),
                                            (0, b"\x00\r"), (2, b"\xff"))
    for n in (48, 49):
        # At the reset, all earlier work stops mattering. The neighbors
        # straddle equality of incoming time and release.
        initial = tuple((0, 1) for _ in range(n))
        updates = tuple((i, (i, 0)) for i in range(0, n, 3))
        yield "jobs", initial, updates + ((25, (big, 3)), (25, (0, 1)), (0, (0, 0)))
        yield "jobs", initial[:24] + ((big, 0),) + initial[25:], updates
        yield "tank", (MAX_LEVEL,) + (MAX_LEVEL - 2,) * (n - 1), tuple(
            (i, v) for i in range(1, n) for v in (0, MAX_LEVEL - 2))

    # Exactly 64 and 65 potential separators, not necessarily all active.
    for k in (64, 65):
        initial = (b"a", b"") * k + (b"\r",)
        edits = tuple((2 * i + 1, b"\xff\n\nxyz\n") for i in range(k))
        edits += tuple((2 * i, b"\x00" * (i % 9)) for i in range(k + 1))
        edits += tuple((2 * i + 1, b"yz") for i in reversed(range(k)))
        yield "text", initial, edits

    # A tied maximum survives until the last correction is undone.
    for k in (127, 128):
        initial = tuple(3 * (i // 2) + 2 for i in range(2 * k))
        edits = tuple((i, initial[i] - 1) for i in range(1, 2 * k, 2))
        yield "tank", initial, edits + tuple((i, initial[i]) for i, _ in reversed(edits))

    # With five editable slots, 68 records miss the compaction threshold
    # by one. At 69 the frozen runs become synthetic records.
    for n in (68, 69):
        points = (0, 6, 7, 35, n - 1)
        for tag, rows, new in (
            ("jobs", tuple((3 * i, i % 6) for i in range(n)), (big, 1)),
            ("text", tuple((b"x\n", b"\x00", b"", b"\r")[i % 4] for i in range(n)),
             b"z\n\n"),
            ("tank", tuple((i * 17) % 101 for i in range(n)), MAX_LEVEL),
        ):
            changes = tuple((i, new) for i in points)
            yield tag, rows, changes + tuple((i, rows[i]) for i in points)


def previews(tag, n):
    # Every position is edited, but no snapshot differs at two positions.
    if tag == "jobs":
        original = (0, 1)
    elif tag == "text":
        original = b"x"
    else:
        original = MAX_LEVEL
    edits = []
    for parity in (0, 1):
        for i in range(parity, n, 2):
            replacement = (n + 2 * i + 1, 2) if tag == "jobs" else (
                b"\n" if tag == "text" else 0)
            edits.extend(((i, replacement), (i, original)))
    return tag, (original,) * n, tuple(edits)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("supply the original module and the proposed implementation")
    direct = reviewed("original", sys.argv[1]).direct
    improved = reviewed("proposed", sys.argv[2]).improved
    retained = []
    count = replies = accepted = 0

    def check(payload):
        nonlocal count, replies, accepted
        expected = reference(payload)
        count += 1
        replies += len(expected)
        evaluated = [("direct", direct(payload)), ("improved", improved(payload))]
        alternate = isolated(payload)
        if alternate is not None:
            accepted += 1
            evaluated.append(("isolated", alternate[0]))
        for name, actual in evaluated:
            if not exact(actual, expected):
                raise AssertionError((name, payload, expected, actual))
        retained.append((expected, evaluated))
        return expected

    for payload in exhaustive():
        expected = check(payload)
        extended = check(lift(payload))
        assert extended == (expected[0],) * 5 + expected
    print("exhaustive and extended", count, "payloads", replies, "scores per method")
    for payload in limits():
        check(payload)
    for n in (128, 256):
        for tag in ("jobs", "text", "tank"):
            payload = previews(tag, n)
            expected = check(payload)
            baseline = 0 if tag == "tank" else n
            assert expected[::2] == (baseline,) * (n + 1)
            for pos, (i, _) in enumerate(payload[2][::2]):
                if tag == "jobs":
                    answer = 2 * n + i + 2
                elif tag == "text":
                    answer = max(i, n - i - 1)
                else:
                    answer = MAX_LEVEL if i else 0
                assert expected[2 * pos + 1] == answer
            _, setup, repairs = isolated(payload)
            # All sites are retained. The text tree includes one final gap.
            leaves = n + (tag == "text")
            height = (leaves - 1).bit_length()
            print(tag, "n", n, "derived_tree_build", (1 << height) - 1,
                  "derived_tree_repairs", 2 * n * height,
                  "prefix_suffix_build", setup, "prefix_suffix_repairs", repairs)
    for expected, evaluated in retained:
        for name, actual in evaluated:
            if not exact(actual, expected):
                raise AssertionError(("retained result changed", name, expected, actual))
    print("PASS", count, "payloads", replies, "scores per full method",
          "shortcut accepted", accepted, "declined", count - accepted)


if __name__ == "__main__":
    main()
