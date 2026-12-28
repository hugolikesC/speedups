"""Bounded differential checks for a grid-based view renderer."""

from html import escape
from importlib.util import module_from_spec, spec_from_file_location
import sys


def load(name, path):
    # The two supplied sources have been reviewed. Import runs their code.
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    kind, data, requests = payload
    entities = {34: "&quot;", 38: "&amp;", 39: "&#x27;", 60: "&lt;", 62: "&gt;"}
    answer = []
    for lo, hi in requests:
        row = []
        for i in range(lo, hi):
            if kind == "html":
                row.append(data[i].translate(entities))
            elif kind == "track":
                row.append(tuple(data[i+1][c] - data[i][c] for c in (0, 1)))
            elif kind == "rgb":
                total = sum(c * w for c, w in zip(data[i], (77, 150, 29)))
                row.append(total // 256)
            else:
                raise ValueError(kind)
        answer.append(bytes(row) if kind == "rgb" else tuple(row))
    return tuple(answer)


def same(got, expected):
    if type(got) is not type(expected):
        return False
    if type(got) is tuple:
        return len(got) == len(expected) and all(same(x, y) for x, y in zip(got, expected))
    return got == expected


def checked(method, job, expected):
    try:
        got = method(job)
    except Exception as exc:
        raise AssertionError(("exception", method.__name__, job)) from exc
    if not same(got, expected):
        # Remove dispensable views while preserving an output mismatch.
        kind, data, views = job
        for i in reversed(range(min(len(views), 64))):
            shorter = views[:i] + views[i+1:]
            probe = (kind, data, shorter)
            if not same(method(probe), reference(probe)):
                views = shorter
        raise AssertionError(("mismatch", method.__name__, (kind, data, views)))
    return got


def samples(n):
    # Consecutive red values give every possible luma remainder modulo 256.
    huge = 1 << 520
    lines = ("", "".join(map(chr, range(128))), "&amp;&#x27;<\">", "''", "plain")
    return (
        ("track", tuple(((-1)**i * (huge + i), i*i - huge) for i in range(n+1))),
        ("html", tuple(lines[i % len(lines)] for i in range(n))),
        ("rgb", tuple((i % 256, 73, 192) for i in range(n))),
    )


def value_block(data, requests):
    """Alternative block renderer for the full-union text examples only."""
    by_value = {}
    block = []
    for line in data:
        if line not in by_value:
            if any(c in line for c in "&<>\"'"):
                by_value[line] = escape(line)
            else:
                by_value[line] = line
        block.append(by_value[line])
    block = tuple(block)
    return tuple(block[a:b] for a, b in requests)


def retained_text(data, result):
    # All strings being compared are simultaneously alive. Count code
    # points belonging to distinct returned objects absent from the source.
    original = {id(s) for s in data}
    sizes = {id(s): len(s) for view in result for s in view}
    return len(sizes), sum(v for key, v in sizes.items() if key not in original)


def main(trial_path, improved_path):
    direct = load("original", trial_path).direct
    improved = load("candidate", improved_path).improved
    previous = None
    jobs = views = 0

    def retained():
        if previous is not None:
            payload, expected, replies = previous
            for name, reply in replies:
                if not same(reply, expected):
                    raise AssertionError(("changed after later calls", name, payload))

    def run(job, demo=False):
        nonlocal previous, jobs, views
        expected = reference(job)
        replies = [(f.__name__, checked(f, job, expected)) for f in (direct, improved)]
        if demo:
            result = value_block(job[1], job[2])
            if not same(result, expected):
                raise AssertionError(("value block", job))
            replies.append(("value_block", result))
        retained()
        previous = (job, expected, replies)
        jobs += 1
        views += len(expected)
        return expected, replies

    # Every subset of the ten possible half-open ranges on three outputs.
    # Translation shifts the grid without changing the selected cells.
    spans = tuple((a, b) for a in range(4) for b in range(a, 4))
    for kind, data in samples(3):
        for mask in range(1 << len(spans)):
            rows = tuple(p for i, p in enumerate(spans) if mask & (1 << i))
            expected, _ = run((kind, data, rows))
            offset = 1 + mask % 7
            padded = (data[0],) * offset + data
            shifted = tuple((a + offset, b + offset) for a, b in rows[::-1] + rows[::2])
            again, _ = run((kind, padded, shifted))
            if not same(again, expected[::-1] + expected[::2]):
                raise AssertionError(("translation", kind, mask))

    for kind, data in samples(0):
        run((kind, data, ()))
        run((kind, data, ((0, 0),) * 3))
    run(("rgb", ((255, 255, 255), (0, 0, 0), (255, 0, 0)), ((1, 3), (0, 2))))
    run(("html", ("", "", "", "", ""), ((0, 5), (4, 5), (3, 3), (0, 1))))

    # The spread sample is disjoint. Only one extra cell is shared, and
    # every left edge is distinct, so the second sort still has 256 items.
    starts = tuple(4 * ((73 * i + 31) % 256) for i in range(256))
    sparse = tuple((a, a + 1 if a else 5) for a in starts)
    assert 0 not in starts[::16] and len(set(starts)) == 256
    total = sum(b - a for a, b in sparse)
    covered = len({i for a, b in sparse for i in range(a, b)})
    print("near disjoint", len(sparse), "requests", total, "positions", covered, "distinct")
    for kind, data in samples(1024):
        run((kind, data, sparse))
        # Widths cross powers of two. Insert late bridges, empty boundary
        # views and exact duplicates after a long prefix of distinct rows.
        for width in (1, 2, 3, 7, 8, 9, 31, 32, 33, 127, 128, 129):
            rows = tuple((a, a + width) for a in starts if a + width <= 1024)
            extras = ((1024, 1024), (0, 0), (513, 513), (300, 724), (0, 1024))
            run((kind, data, rows + extras + rows[::11]))
            run((kind, data, extras[::-1] + rows[::-1]))

    chain = tuple((a, a + 9) for a in range(0, 256, 8))
    clean = "pending " * 128
    special = "&" + clean[1:]
    examples = (
        ("one-change", (clean,) * 123 + (special,) + (clean,) * 133),
        ("different-clean", tuple(f"{i:04d}" + clean[4:] for i in range(257))),
        ("quote-run", ('"' * 512,) * 257),
    )
    print("text counts are distinct returned string objects and fresh retained characters")
    for name, data in examples:
        expected, replies = run(("html", data, chain), demo=True)
        print(name, *(f"{method}={retained_text(data, answer)}" for method, answer in replies))
    run(("track", ((0, 0), (1, -1)), ((0, 1),)))
    retained()
    print("PASS", jobs, "jobs", views, "complete views per method")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("expected original and improved modules")
    main(*sys.argv[1:])
