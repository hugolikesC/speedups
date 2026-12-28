"""Differential tests and an output-sensitive replay for inspected modules."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scalar(kind, page):
    out = bytearray()
    if kind == "time":
        for i in range(0, len(page), 2):
            m = page[i] + 256 * page[i + 1]
            assert m < 1440
            out.extend(f"{m // 60:02d}:{m % 60:02d}".encode("ascii"))
    else:
        for i in range(0, len(page), 3):
            a, b, c = page[i:i + 3]
            if kind == "rgb":
                out.append((77 * a + 150 * b + 29 * c + 128) // 256)
            elif kind == "stock":
                supply = a + b
                out.append(c - supply if c > supply else 0)
            else:
                raise ValueError(kind)
    return bytes(out)


def reference(payload):
    kind, pages = payload
    return tuple(scalar(kind, page) for page in pages)


def gated(module, payload):
    """Use the submitted discovery and conversion unchanged. Gate only replay."""
    kind, pages = payload
    width, stride = (2, 5) if kind == "time" else (3, 1)
    data, edits = module._collect(pages, width, stride)
    converted = (module._minutes(data) if kind == "time"
                 else module._triples(data, kind == "rgb"))
    output = []
    result = b""
    working = None
    cursor = candidates = reused = 0
    for edit in edits:
        if edit is None:
            output.append(result)
            continue
        if type(edit) is int:
            end = cursor + edit
            if len(result) == edit:
                candidates += edit
            if len(result) == edit and converted.startswith(result, cursor, end):
                reused += 1
            else:
                result = converted[cursor:end]
                working = None
            cursor = end
        else:
            ranges = ((edit,) if type(edit) is tuple
                      else ((lo, hi, hi - lo) for lo, hi in edit))
            changed = False
            for lo, hi, size in ranges:
                piece = converted[cursor:cursor + size]
                cursor += size
                if size == hi - lo:
                    candidates += size
                    if result.startswith(piece, lo, hi):
                        continue
                if working is None:
                    working = bytearray(result)
                working[lo:hi] = piece
                changed = True
            if changed:
                result = bytes(working)
            else:
                reused += 1
        output.append(result)
    assert cursor == len(converted)
    return tuple(output), (len(data) // width, candidates, reused)


def minute(m):
    return m.to_bytes(2, "little")


def transitions(kind):
    records = {
        "rgb": (b"\0\0\0", b"\0\x80\xff", b"\xff\x80\0"),
        "stock": (b"\0\0\0", b"\0\0\xff", b"\xff\0\xff"),
        "time": (minute(0), minute(256), minute(1439)),
    }[kind]
    short = [b"".join(items) for n in range(3)
             for items in product(records, repeat=n)]
    # Every three-page history appears contiguously, including empty pages.
    return tuple(page for triple in product(short, repeat=3) for page in triple)


def boundaries(width):
    versions = []
    for phase in range(width):
        for gap in (62, 63, 64, 65, 127, 128, 129):
            first = 2 * width + phase
            middle = first + gap + 1
            last = middle + 67
            page = bytearray((last // width + 4) * width)
            old = bytes(page)
            for pos in (first, middle, last):
                page[pos] = 1
            altered = bytes(page)
            pivot = (middle // width) * width
            inserted = altered[:pivot] + bytes(width) + altered[pivot:]
            versions.extend((old, altered, inserted, inserted, altered, old))
    for count in range(128 // width - 1, 128 // width + 3):
        page = bytearray((count + 4) * width)
        versions.append(bytes(page))
        page[2 * width] = page[(count + 2) * width - 1] = 1
        versions.append(bytes(page))
    return tuple(versions)


def arithmetic(kind):
    if kind == "time":
        items = [minute(m) for k in range(720) for m in (k, 1439 - k)]
    elif kind == "stock":
        items = []
        for total in range(511):
            for a in (max(0, total - 255), total // 2, min(255, total)):
                for target in (0, 255, total - 1, total, total + 1):
                    if 0 <= target <= 255:
                        items.append(bytes((a, total - a, target)))
    else:
        items = [bytes((r, g, b)) for g, b in product((0, 255), repeat=2)
                 for r in range(256)]
    return (b"".join(items), b"", b"".join(reversed(items)), b"",
            b"".join(items[1:]), b"".join(items[1:]) + items[0])


def deliveries(mixed):
    # Some products remain in surplus, others still have an outstanding order.
    page = bytearray()
    for i in range(2048):
        page.extend((30 + i % 37, 12 + i % 13, 180 if i % 2 else 25))
    pages = [bytes(page)]
    for k in range(96):
        index = (37 * k) % 2048
        start = 3 * index
        page[start] += 1
        if not (mixed and k % 8 == 7):
            page[start + 1] -= 1
        pages.append(bytes(page))
    return tuple(pages)


def palette(mixed):
    # Red and blue adjustments cancel exactly in the weighted sum.
    page = bytearray()
    for i in range(1025):
        page.extend((i % 201, i % 210, 77 + i % 179))
    pages = [bytes(page)]
    for k in range(32):
        for index in (k, 1024 - k):
            j = 3 * index
            page[j] += 29
            page[j + 2] -= 77
        if mixed and k % 4 == 3:
            page[3 * (1024 - k) + 1] += 8
        pages.append(bytes(page))
    return tuple(pages)


def late_difference():
    # Trigger full-page conversion. Only the last output byte changes.
    return tuple(bytes((40 + k, 110 - k, 200)) * 2047
                 + bytes((40 + k, 100, 250)) for k in range(33))


def retained_bytes(result):
    # Every inner object remains live while its identity is counted.
    return sum({id(item): len(item) for item in result}.values())


def verify(name, source, expected, actual):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((name, source, "wrong outer type or length"))
    for index, (want, got) in enumerate(zip(expected, actual)):
        if type(got) is not bytes or got != want:
            raise AssertionError((name, source, "snapshot", index, "expected", want,
                                  "received", got))


def main(original, proposed):
    trial = load("original", original)
    module = load("proposal", proposed)
    saved = []
    total = 0

    def check(name, kind, pages):
        nonlocal total
        payload = kind, pages
        expected = reference(payload)
        direct = trial.direct(payload)
        submitted = module.improved(payload)
        verify(name, "direct", expected, direct)
        verify(name, "improved", expected, submitted)
        guarded, stats = gated(module, payload)
        verify(name, "gated", expected, guarded)
        saved.append((name, expected, direct, submitted, guarded))
        total += len(pages)
        return submitted, guarded, stats

    for kind in ("rgb", "stock", "time"):
        width = 2 if kind == "time" else 3
        check(kind + " empty batch", kind, ())
        check(kind + " empty pages", kind, (b"",) * 3)
        check(kind + " histories", kind, transitions(kind))
        check(kind + " gaps", kind, boundaries(width))
        check(kind + " arithmetic", kind, arithmetic(kind))

    print("case | pages | records converted | candidate comparison bytes | "
          "changed inputs with equal outputs | retained bytes submitted and gated")
    for name, kind, pages, changes in (
        ("deliveries", "stock", deliveries(False), 0),
        ("mixed deliveries", "stock", deliveries(True), 12),
        ("palette", "rgb", palette(False), 0),
        ("mixed palette", "rgb", palette(True), 8),
        ("late difference", "stock", late_difference(), 32),
    ):
        submitted, guarded, stats = check(name, kind, pages)
        assert len(set(pages)) == len(pages)
        assert len(set(submitted)) == changes + 1
        assert stats[2] == len(pages) - 1 - changes
        assert retained_bytes(guarded) == (changes + 1) * len(submitted[0])
        if name == "late difference":
            assert all(a[:-1] == b[:-1] and a[-1] != b[-1]
                       for a, b in zip(submitted, submitted[1:]))
        print(name, len(pages), *stats, retained_bytes(submitted), retained_bytes(guarded))

    for name, expected, direct, submitted, guarded in saved:
        verify(name, "retained direct", expected, direct)
        verify(name, "retained improved", expected, submitted)
        verify(name, "retained gated", expected, guarded)
    print("passed", len(saved), "batches and", total, "snapshots per method")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original and proposed Python modules in order.")
    main(*sys.argv[1:])
