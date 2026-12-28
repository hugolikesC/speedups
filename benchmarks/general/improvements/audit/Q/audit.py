"""Check full online replies and examine repeated totals across table versions."""

import importlib.util
from bisect import bisect_left
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def totals_stream(payload):
    """Re-read every record after every assignment, even a repeated one."""
    _, groups, initial, edits = payload
    values = list(initial)

    def read():
        return tuple(sum(values[x] for x in group) for group in groups)

    yield read()
    for code, value in edits:
        values[code] = value
        yield read()


def render(kind, groups, totals):
    if kind == "image":
        pixels = []
        for group, total in zip(groups, totals):
            whole, remainder = divmod(total, len(group))
            pixels.append(whole + int(2 * remainder >= len(group)))
        return bytes(pixels)
    if kind == "archive":
        offsets = [0]
        for total in totals:
            end = offsets[-1] + 8 + total
            offsets.append(end + (-end) % 16)
        return tuple(offsets)
    if kind == "services":
        order = sorted(range(len(groups)), key=lambda i: (-totals[i], i))
        return tuple((i, totals[i]) for i in order)
    raise ValueError(kind)


def reference(payload):
    return tuple(render(payload[0], payload[1], totals)
                 for totals in totals_stream(payload))


def exact(got, wanted):
    if type(got) is not type(wanted):
        return False
    if type(wanted) is tuple:
        return len(got) == len(wanted) and all(
            exact(a, b) for a, b in zip(got, wanted))
    return got == wanted


def repair_one(totals, entries):
    """Look for a ranking with just one changed service."""
    for old, ranking in entries:
        changed = None
        for i, (a, b) in enumerate(zip(old, totals)):
            if a != b:
                if changed is not None:
                    break
                changed = i
        else:
            if changed is not None:
                order = [row for row in ranking if row[0] != changed]
                score = totals[changed]
                slot = bisect_left(order, (-score, changed), key=lambda p: (-p[1], p[0]))
                order.insert(slot, (changed, score))
                return tuple(order)
    return None


def two_recent(payload, repair=False):
    """An independent model of a cache immediately before final formatting."""
    entries = []
    history = []
    builds = repairs = 0
    for totals in totals_stream(payload):
        for i, (key, reply) in enumerate(entries):
            if totals == key:
                entries.insert(0, entries.pop(i))
                break
        else:
            reply = repair_one(totals, entries) if repair and payload[0] == "services" else None
            if reply is None:
                reply = render(payload[0], payload[1], totals)
                builds += 1
            else:
                repairs += 1
            entries.insert(0, (totals, reply))
            del entries[2:]
        history.append(reply)
    return tuple(history), builds, repairs


def tiny():
    # All ordered pairs of groups of length at most two over two extreme codes.
    rows = tuple(bytes(row) for n in range(3) for row in product((0, 255), repeat=n))
    for kind, lo, hi in (("image", 0, 255), ("archive", 1, 255), ("services", 0, 1)):
        choices = tuple(product((0, 255), (lo, hi)))
        for a, b in product((lo, hi), repeat=2):
            table = bytes([a]) + bytes([lo]) * 254 + bytes([b])
            reset = ((0, a), (255, b))
            edits = tuple(edit for u, v in product(choices, repeat=2)
                          for edit in (u, v, *reset))
            valid = rows[1:] if kind == "image" else rows
            for groups in product(valid, repeat=2):
                yield kind, groups, table, edits
        yield kind, (), bytes([lo]) * 256, ((0, hi), (0, lo))
        yield kind, (b"\0",), bytes([hi]) * 256, ()


def boundaries():
    # Force both sides of a rounding threshold and very bright pixel values.
    palette = bytes(range(256))
    sizes = (1, 2, 3, 5, 7, 8, 15, 16, 255, 256, 257, 768, 769, 4368, 4369)
    mixed = []
    for n in sizes:
        half = (n + 1) // 2
        tiles = tuple(b"\xff" * k + b"\xfe" * (n - k)
                      for k in (half - 1, half, min(n, half + 1), n))
        mixed.extend(tiles[:2])
        yield "image", tiles, palette, ((255, 0), (254, 0), (254, 254), (255, 255))
    yield "image", tuple(mixed), palette, ((1, 255), (254, 255), (255, 0), (254, 0))

    # Empty blocks still require headers. Some edits stay within one pad interval.
    for count in (1, 2, 63, 64, 65, 129):
        sizes = (0, 1, 7, 8, 9, 15, 16, 17, 23, 24, 25)
        rows = tuple(bytes([i % 3]) * sizes[i % len(sizes)] for i in range(count))
        edits = ((1, 2), (1, 3), (1, 8), (1, 9), (2, 255), (0, 255),
                 (1, 255), (2, 1), (1, 1), (0, 1))
        yield "archive", rows, bytes([1]) * 256, edits

    table = bytes(i % 2 for i in range(256))
    for n in (0, 1, 255, 256, 65520, 65521, 65535, 65536):
        rows = (b"\xff" * n, b"", b"\x00" * n, b"\x01" * n)
        yield "services", rows, table, ((0, 1), (1, 0), (255, 0), (0, 0), (255, 1))


def broad_edits():
    # The first two bands have combined sizes 511 and 513. The rest have 512.
    alphabet = bytes(range(256))
    groups = (alphabet * 7, b"\x20" + (alphabet * 9)[1:])
    table = bytes(i % 2 for i in range(256))
    order = tuple((97 * i + 13) % 256 for i in range(256))
    changes = tuple((k, 1 - table[k]) for k in order)
    undo = tuple((k, table[k]) for k in reversed(order))
    return "services", groups, table, changes + undo


def relabel(payload):
    kind, groups, initial, edits = payload
    labels = tuple((197 * i + 11) % 256 for i in range(256))
    table = bytearray(256)
    for k, value in enumerate(initial):
        table[labels[k]] = value
    rows = tuple(bytes(labels[x] for x in reversed(g)) for g in groups)
    return kind, rows, bytes(table), tuple((labels[k], v) for k, v in edits)


def swap_stream(kind, drift=0):
    """Move 64 settings between paired codes, one assignment at a time."""
    low, high = {"image": (0, 255), "archive": (1, 17), "services": (0, 1)}[kind]
    rows = []
    for i in range(64):
        repeats = 1 + (3 * i + 1) % 4
        cycle = bytes((j + i) % 128 for j in range(128))
        rows.append(cycle * repeats + b"\x80" * (64 * (4 - repeats)))
    for i in range(drift):
        rows[i] += bytes(range(64, 128))
    table = bytes(high if i < 64 or i == 128 else low for i in range(256))
    edits = tuple(edit for i in range(64) for edit in ((i, low), (i + 64, high)))
    return kind, tuple(rows), table, edits


def distinct_tables(payload):
    table = bytearray(payload[2])
    seen = {bytes(table)}
    for k, v in payload[3]:
        table[k] = v
        seen.add(bytes(table))
    return len(seen)


def main():
    if len(sys.argv) != 3 or not __debug__:
        raise SystemExit("Supply trial.py and improved.py with assertions enabled")
    direct = load("original", sys.argv[1]).direct
    candidate = load("proposal", sys.argv[2]).improved
    saved = []
    replies = 0

    def check(label, job):
        nonlocal replies
        expected = reference(job)
        actual = direct(job), candidate(job)
        for fn, result in zip((direct, candidate), actual):
            if not exact(result, expected):
                prefix = job
                if type(result) is tuple:
                    for step, (a, b) in enumerate(zip(result, expected)):
                        if not exact(a, b):
                            short = (*job[:3], job[3][:step])
                            if not exact(fn(short), reference(short)):
                                prefix = short
                            break
                raise AssertionError(("mismatch", label, fn.__name__, prefix))
        saved.append((label, expected, actual))
        replies += len(expected)
        return actual[1]

    for name, jobs in (("small", tiny()), ("boundary", boundaries())):
        for i, job in enumerate(jobs):
            result = check((name, i, job[0]), job)
            if job[0] == "services":
                assert exact(two_recent(job, repair=True)[0], result), (name, i)

    broad = broad_edits()
    history = check("all codes", broad)
    assert exact(history[0], history[-1])
    assert exact(check("relabel and reverse", relabel(broad)), history)
    for n in (0, 8, 9, 40, 41, 256, 257):
        assert exact(check(("prefix", n), (*broad[:3], broad[3][:n])), history[:n + 1])

    for kind, drift in (("services", 0), ("archive", 0), ("image", 0),
                        ("services", 1), ("services", 2)):
        job = swap_stream(kind, drift)
        title = f"{kind} with {drift} drifting groups"
        history = check(title, job)
        modeled, builds, _ = two_recent(job)
        assert exact(modeled, history)
        assert distinct_tables(job) == len(history) == 129
        assert len(set(history)) == builds == (129 if drift else 2)
        # Compare identity only while the complete histories remain live.
        objects = len({id(row) for row in history})
        print(title, "bytes", sum(map(len, job[1])), "table versions", len(history),
              "distinct replies", len(set(history)), "reply objects", objects,
              "two-entry model renders", builds)
        if kind == "services":
            def pair_count(rows):
                return len({id(pair) for row in rows for pair in row})
            repaired, sorts, patches = two_recent(job, repair=True)
            assert exact(repaired, history)
            assert (sorts, patches) == ((2, 0), (2, 127), (129, 0))[drift]
            print("  retained service pairs, proposal", pair_count(history),
                  "model", pair_count(modeled), "with repair", pair_count(repaired))
            print("  repair model sorts", sorts, "single replacements", patches)
            assert tuple(i for i, _ in history[0]) != tuple(i for i, _ in history[1])

    for label, expected, actual in saved:
        for result in actual:
            if not exact(result, expected):
                raise AssertionError(("retained answer changed", label))
    print("Passed", len(saved), "jobs and", replies, "replies per method, including rechecks")


if __name__ == "__main__":
    main()
