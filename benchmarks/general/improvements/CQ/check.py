"""Compare complete replies. Supply the two reviewed, trusted source files."""

import importlib.util
from collections import OrderedDict
from itertools import product
import sys

from improved import improved, _collect


def load_source(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(tag, page):
    if tag == "time":
        fields = []
        for i in range(0, len(page), 2):
            minute = page[i] + 256 * page[i + 1]
            fields.append(f"{minute // 60:02d}:{minute % 60:02d}")
        return "".join(fields).encode("ascii")
    triples = zip(page[::3], page[1::3], page[2::3])
    if tag == "rgb":
        return bytes((128 + 77 * a + 150 * b + 29 * c) // 256 for a, b, c in triples)
    return bytes(c - a - b if c > a + b else 0 for a, b, c in triples)


def dimensions(tag):
    return (2, 5) if tag == "time" else (3, 1)


def records(job):
    """Input records sent for conversion under each repair policy."""
    tag, pages = job
    width, stride = dimensions(tag)
    direct = block = span = packed = 0
    cache = OrderedDict()
    old = b""
    for page in pages:
        n = len(page) // width
        direct += n
        for offset in range(0, len(page), 16 * width):
            key = page[offset:offset + 16 * width]
            if key in cache:
                cache.move_to_end(key)
            else:
                block += len(key) // width
                cache[key] = None
                if len(cache) > 256:
                    cache.popitem(last=False)
        if page != old:
            packed += n
        if len(page) != len(old) or len(page) > 8192:
            span += n
        elif page != old:
            positions = [i // width for i, (x, y) in enumerate(zip(old, page)) if x != y]
            count = positions[-1] - positions[0] + 1
            span += n if 8 * count >= 7 * n else count
        old = page
    batch, _ = _collect(pages, width, stride)
    return direct, block, span, packed, len(batch) // width


def edges(tag):
    width, _ = dimensions(tag)
    zero = bytes(width)
    if tag == "time":
        codes = [n.to_bytes(2, "little") for n in range(1440)]
        bits = 11
    else:
        values = (0, 1, 2, 63, 127, 128, 129, 254, 255)
        codes = [bytes(t) for t in product(values, repeat=3)]
        codes += [bytes((v, 53, 208)) for v in range(256)]
        codes += [bytes((a, 11, a + 11 + offset))
                  for a in range(244) for offset in (-1, 0, 1)]
        bits = 24
    one = (1).to_bytes(width, "little")
    data = b"".join(codes)
    yield "empty job", ()
    yield "empty pages", (b"", b"", b"")
    yield "one record", (zero, zero, one, b"", one, zero, b"")
    yield "lane limits", (data, data, b"".join(reversed(codes)), data[width:])
    yield "resizes", (
        data, data + zero, data, one + data, data, data[:3*width] + zero + data[3*width:],
        data, zero * 9, zero * 7, zero * 12, one * 11, one * 11, b"", data,
    )
    yield "all short transitions", tuple(
        a for left in range(16) for right in range(16)
        for a in (zero * left + one * right, one * right + zero * left))
    yield "bit positions", (zero * 5,) + tuple(
        zero * index + (1 << bit).to_bytes(width, "little") + zero * (4 - index)
        for index in range(5) for bit in range(bits))
    base = zero * 4201
    distant = one + base[width:-width] + one
    yield "large distant edits", (base, distant, distant, base, base + one, base)
    varied = b"".join(((i + i // 1440) % 1440).to_bytes(width, "little")
                      for i in range(4201))
    bookends = bytearray(varied)
    bookends[0] ^= 1
    bookends[-width] ^= 1
    changed = bytes(bookends)
    yield "varied distant edits", (varied, changed, changed, varied, varied + one, varied)
    sparse = bytearray(zero * 512)
    for i in (0, 256, 511):
        sparse[i * width] = 1
    yield "misleading probes", (zero * 512, bytes(sparse), zero * 512)
    for gap in (63, 64, 65, 127, 128, 129):
        page = bytearray(zero * 256)
        for i in (1, 2 + gap, 3 + 2 * gap, len(page) - 2):
            page[i] = 1
        yield f"byte gap {gap}", (zero * 256, bytes(page), zero * 256)


def jobs(trial):
    for seed in (1, 2):
        for name, job in trial.cases(seed).items():
            yield f"seed {seed} {name}", job, True
    for tag in ("rgb", "stock", "time"):
        for name, pages in edges(tag):
            yield f"{tag} {name}", (tag, pages), name in {
                "resizes", "large distant edits", "varied distant edits", "misleading probes"}


def main(paths):
    if len(paths) != 2:
        raise SystemExit("Supply trial.py and competitor.py in that order")
    trial = load_source("original", paths[0])
    rival = load_source("challenger", paths[1])
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    failures = []
    total = count = 0
    print("Rendered records in order of direct, block LRU, changed span, packed, batch")
    for name, job, show in jobs(trial):
        tag, pages = job
        expected = tuple(reference(tag, page) for page in pages)
        if show:
            print(name, records(job))
        for fn in methods:
            try:
                actual = fn(job)
                if type(actual) is not tuple or any(type(x) is not bytes for x in actual):
                    raise AssertionError("wrong result types")
                if actual != expected:
                    if len(actual) != len(expected):
                        raise AssertionError("wrong snapshot count")
                    index = next(i for i in range(len(pages)) if expected[i] != actual[i])
                    raise AssertionError(f"wrong page {index}")
                saved.append((name, fn.__name__, actual, expected))
            except Exception as error:
                failures.append((name, fn.__name__, repr(error)))
        total += len(pages)
        count += 1
    for name, fn, actual, expected in saved:
        if actual != expected:
            failures.append((name, fn, "earlier reply changed"))
    print(count, "jobs", total, "snapshots per method", len(methods), "methods")
    if failures:
        for failure in failures:
            print("FAIL", failure)
        raise SystemExit(1)
    print("All complete replies, types and retained answers agree")


if __name__ == "__main__":
    main(sys.argv[1:])
