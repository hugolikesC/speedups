"""Independent checks of immutable line, gap and queue replies."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    kind, column, data, requests = job
    if kind == "line":
        lines = [bytearray()]
        for byte in column:
            if byte == 10:
                lines.append(bytearray())
            else:
                lines[-1].append(byte)
        return tuple(bytes(lines[i]) if i < len(lines) else None for i in requests)
    answers = []
    for key, a, b in requests:
        matches = tuple(item for label, item in zip(column, data) if label == key)
        if kind == "gap":
            answers.append(matches[b] - matches[a] if b < len(matches) else None)
        else:
            answers.append(matches[a:None if b is None else a + b])
    return tuple(answers)


def exact(left, right, where):
    if type(left) is not type(right):
        raise AssertionError((where, type(left), type(right)))
    if type(right) is tuple:
        if len(left) != len(right):
            raise AssertionError((where, len(left), len(right)))
        for i, (actual, expected) in enumerate(zip(left, right)):
            exact(actual, expected, where + (i,))
    elif left != right:
        raise AssertionError((where, left, right))


def suffix_demo(job, evaluate):
    """Demonstrate reuse for a run beginning with an unbounded page."""
    kind, labels, rows, requests = job
    key, offset, count = requests[0]
    assert kind == "page" and count is None
    tail, = evaluate((kind, labels, rows, requests[:1]))
    answers = [tail]
    for name, start, count in requests[1:]:
        assert (name, start) == (key, offset)
        answers.append(tail if count is None or count >= len(tail) else tail[:count])
    return tuple(answers)


def retained_slots(answers):
    """Count record positions once per distinct live inner tuple."""
    pages = []
    for page in answers:
        if all(page is not previous for previous in pages):
            pages.append(page)
    return len(pages), sum(map(len, pages))


def tiny():
    for n in range(6):
        for source in product((0, 10, 255), repeat=n):
            requests = tuple(range(n + 2, -1, -1)) + (0, 1, 0)
            yield "line", bytes(source), None, requests
    for n in range(7):
        queries = tuple((c, lo, hi) for hi in reversed(range(n + 2))
                        for c in (255, 0, 1) for lo in range(hi + 1))
        ticks = tuple(i // 2 - 7 for i in range(n))
        for source in product((0, 255), repeat=n):
            yield "gap", bytes(source), ticks, queries
    for n in range(6):
        queries = tuple((key, offset, count) for offset in range(n + 2)
                        for key in ("in", 1, "out") for count in (0, 1, 2, n + 1, None))
        rows = tuple((i % 2, b"item") for i in range(n))
        for source in product(("in", 1), repeat=n):
            yield "page", source, rows, queries


def boundaries():
    big = 10 ** 60
    for op, column, data in (("line", b"\n", None), ("gap", b"x", (7,)),
                             ("page", ("x",), (0,))):
        yield op, column, data, ()
    tail = b"\n" * 512 + b"v\n" * 256 + b"w" * 1024 + b"\nlast\r\n"
    for width in (1023, 1024, 1025):
        for source in (b"p" * (width - 1) + b"\n", b"p" * width,
                       b"p" * (width - 1) + b"\n" + tail):
            yield "line", source, None, (big, 2, 0, 1, 513, 512, 511, 767, 768,
                                         769, 770, 771, 772, 773, 0, 770)
    yield "line", b"b" * 3072 + b"\n", None, (1, 2, 0, 1, big)
    yield "page", (1, "1", 1), (b"a", b"b", b"a"), ((1, 0, None),)
    yield "page", (), (), ((1, 0, big),)
    yield "page", ("k",) * 1536, tuple(range(1536)), (
        ("k", 128, 4), ("k", 511, 514), ("k", 1500, None),
        ("k", big, big), ("k", 0, big), ("k", 0, 0))


def interleave(job, spacer):
    kind, column, data, queries = job
    assert all(key != spacer for key, _, _ in queries)
    items = [x for key in column for x in (spacer, key)]
    expanded = bytes(items) if kind == "gap" else tuple(items)
    values = tuple(value for value in data for _ in range(2))
    return kind, expanded, values, queries


def changing_layout():
    source = b"x" * 64 + b"y" * 1024 + b"xz" * 256 + b"x" * 512 + b"xzzzz" * 125
    ticks = tuple(10 ** 36 + i * i for i in range(len(source)))
    ranks = ((120, 0, 63), (120, 5, 64), (120, 64, 64), (120, 63, 320),
             (120, 2, 832), (120, 956, 956), (120, 0, 957), (120, 4, 5),
             (121, 0, 1023), (121, 1, 1024), (122, 0, 10 ** 60),
             (122, 63, 64), (122, 0, 755), (122, 0, 756), (0, 0, 64))
    yield ("gap", source, ticks, ranks), 254
    labels = ("a", "b") * 2048
    rows = tuple((i % 37, (i % 5,)) for i in range(len(labels)))
    # The first shared prefix ends before a private cut. Later probes
    # grow shared storage into the directory before a spanning request.
    requests = (("a", 0, 1), ("a", 192, 1), ("b", 64, 90), ("a", 60, 300),
                ("a", 63, 2), ("a", 2047, 3), ("absent", 0, 1),
                ("b", 512, 7), ("a", 60, 300), ("b", 2048, None),
                ("a", 0, None), ("a", 10 ** 60, 0), ("b", 7, 10 ** 60))
    yield ("page", labels, rows, requests), "spacer"


def main(original, proposal):
    direct = load("original", original).direct
    improved = load("proposal", proposal).improved
    saved = []
    counts = {}
    request_count = 0

    def check(job, retain=False):
        nonlocal request_count
        kind = job[0]
        index = counts.get(kind, 0)
        counts[kind] = index + 1
        request_count += len(job[3])
        expected = reference(job)
        for method in (direct, improved):
            tag = (kind, index, method.__name__)
            try:
                actual = method(job)
                exact(actual, expected, tag)
            except Exception:
                print("Failing case", tag, "requests", job[3])
                raise
            if retain:
                saved.append((actual, expected, tag))
        return actual

    # A dashboard pins one cursor, then tries different page capacities.
    labels = tuple("open" if i % 2 == 0 else i for i in range(4096))
    data = tuple(i % 97 for i in range(len(labels)))
    for offset in (0, 1, 128):
        available = 2048 - offset
        capacities = (None,) + tuple(range(available, available + 31))
        queries = tuple(("open", offset, n) for n in capacities)
        job = "page", labels, data, queries
        actual = check(job, True)
        demo = suffix_demo(job, improved)
        exact(demo, actual, ("suffix", offset))
        saved.append((demo, actual, ("suffix", offset)))
        print("offset", offset, "distinct tuples and retained record slots",
              retained_slots(actual), "with suffix reuse", retained_slots(demo))

    diverse = tuple(("open", 128, n) for n in (None, 0, 127, 1920, 1, 1921, None))
    job = "page", labels, data, diverse
    exact(suffix_demo(job, improved), check(job), ("clipped",))
    check(("page", labels, data, tuple(("open", 0, i) for i in range(1, 33))))
    for job in tiny():
        check(job)
    for job in boundaries():
        check(job)
    for job, spacer in changing_layout():
        exact(check(job, True), check(interleave(job, spacer), True), ("spacer", job[0]))
    for actual, expected, tag in saved:
        exact(actual, expected, tag)
    print("Checked jobs", counts, "requests", request_count,
          "retained replies", len(saved))


if __name__ == "__main__":
    main(*sys.argv[1:])
