"""Standalone correctness checks for literal separator counting."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    # Advance one byte so a shared LF can start the next match.
    count = 0
    start = data.find(b"\n---\n")
    while start >= 0:
        count += 1
        start = data.find(b"\n---\n", start + 1)
    return count, data[:4], data[-4:]


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == 3
    number, prefix, suffix = actual
    assert type(number) is int and 0 <= number < 2**128
    assert type(prefix) is type(suffix) is bytes and max(len(prefix), len(suffix)) <= 4
    assert actual == expected, (actual, expected)


def check_value(counter, doc, result, saved):
    want = reference(doc)
    same(scan(doc), want)
    same(result, want)
    same(counter.value(), want)
    same(counter.value(), want)
    saved.append((result, want))
    return want


def three_parts(x, y, z, want):
    a, b, c = scan(x), scan(y), scan(z)
    same(merge(merge(a, b), c), want)
    same(merge(a, merge(b, c)), want)


def boundaries():
    for doc in (b"", b"---\n", b"\n---", b"\n---\r\n", b"\n------\n",
                b"\n---\n---\n", b"\xff\n---\n---\n---\n\x00", b"\r\n---\n\x80"):
        want = reference(doc)
        same(scan(doc), want)
        pieces = scan(b"")
        for byte in doc:
            pieces = merge(pieces, scan(bytes([byte])))
        same(pieces, want)
        for i in range(len(doc) + 1):
            for j in range(i, len(doc) + 1):
                three_parts(doc[:i], doc[i:j], doc[j:], want)

    # Match starts on either side of internal scan block boundaries.
    for edge in (65_536, 131_072):
        for pos in range(edge - 5, edge + 2):
            doc = b"x" * pos + b"\n---\n---\n" + b"x" * 16
            same(scan(doc), reference(doc))
    dense = b"\n" + b"---\n" * 40_000
    same(scan(dense), (40_000, dense[:4], dense[-4:]))
    counter = special(dense, scan, merge)
    # Exercise scans with a nonzero starting offset over a block boundary.
    start, stop = 31, 31 + 65_544
    same(counter.replace(start, stop, b""), reference(dense[:start] + dense[stop:]))
    same(counter.replace(start, start, dense[start:stop]), reference(dense))


def local_edits():
    # Every surrounding byte is LF, a hyphen or some other byte. Padding
    # keeps these edits on the two-window path even for the full context.
    for context in product(b"\n-\x00", repeat=8):
        left = b"left padding" + bytes(context[:4])
        right = bytes(context[4:]) + b"right padding"
        pos = end = len(left)
        counter = special(left + right, scan, merge)
        for center in (b"\n", b"-", b"\x00", b""):
            want = reference(left + center + right)
            same(counter.replace(pos, end, center), want)
            same(counter.value(), want)
            end = pos + len(center)


def generated(seed):
    samples = cases(seed)
    assert tuple(samples) == ("workshop-separators",)
    assert samples == cases(seed)
    initial, read, join, edits = samples["workshop-separators"]
    assert type(initial) is bytes and len(initial) <= 512 * 1024
    assert type(edits) is list and 48 <= len(edits) <= 128
    doc, total, saved = initial, len(initial), []
    counter = special(doc, read, join)
    want = check_value(counter, doc, counter.value(), saved)
    kinds = set()
    realignments = jumps = double_repairs = previous = 0
    search_ranges, suffix_lengths = len(initial), 0
    for edit in edits:
        assert type(edit) is tuple and len(edit) == 3
        i, j, data = edit
        assert type(i) is type(j) is int and 0 <= i <= j <= len(doc)
        assert type(data) is bytes and len(data) <= 512 * 1024
        kinds.add((i < j, bool(data)))
        realignments += j - i != len(data)
        jumps += abs(i - previous) > 32 * 1024
        previous = i
        left, right = doc[:i], doc[j:]
        context = min(len(left), 4) + min(len(right), 4)
        if j - i != len(data):
            suffix_lengths += len(right)
        doc = left + data + right
        if i != j or data:
            search_ranges += min(len(doc), j - i + len(data) + 2 * context)
        assert len(doc) <= 512 * 1024
        total += len(doc)
        before = want[0]
        want = check_value(counter, doc, counter.replace(*edit), saved)
        double_repairs += data == b"\n" and want[0] == before + 2
        three_parts(left, data, right, want)
    assert 1_000_000 <= total <= 20_000_000
    assert {(True, False), (False, True), (True, True)} <= kinds
    assert jumps >= 12 and realignments > len(edits) // 2 and double_repairs
    for result, expected in saved:
        same(result, expected)
    print(f"seed {seed}   edits {len(edits)}   cumulative bytes {total}"
          f"   resizes {realignments}   jumps over 32 KiB {jumps}\n"
          f"  search ranges {search_ranges}   suffix lengths on resize {suffix_lengths}")
    return initial, edits


def stress(seed):
    rng = Random(seed)
    docs = [b"\n------\n", bytes(range(256))]
    counters = [special(doc, scan, merge) for doc in docs]
    saved = []
    for counter, doc in zip(counters, docs):
        check_value(counter, doc, counter.value(), saved)
    for k in range(512):
        slot = k % 2
        doc, counter = docs[slot], counters[slot]
        n = len(doc)
        i = rng.randrange(n + 1)
        j = rng.randrange(i, n + 1)
        step = (k // 2) % 32
        if k == 0:
            i, j, data = 4, 4, b"\n"  # Create two starts.
        elif k == 2:
            i, j, data = 4, 5, b""    # Remove both.
        elif step == 4:
            i, j, data = 0, n, b""
        elif step == 5:
            i, j, data = 0, 0, b"\n" + b"---\n" * 80
        elif step == 6:
            i, j, data = 5, n - 5, rng.randbytes(37)
        elif step == 7:
            i, j, data = 0, n, doc
        elif step == 8:
            j, data = i, b""
        elif step in (9, 10):
            i = j = 0 if step == 9 else n
            data = b"\x00\xff\n---\n"
        else:
            data = rng.choice((b"", b"-", b"\n", b"\n---\n---\n",
                               rng.randbytes(rng.randrange(256))))
        docs[slot] = updated = doc[:i] + data + doc[j:]
        want = check_value(counter, updated, counter.replace(i, j, data), saved)
        same(counters[1 - slot].value(), reference(docs[1 - slot]))
        a = rng.randrange(len(updated) + 1)
        b = rng.randrange(a, len(updated) + 1)
        three_parts(updated[:a], updated[a:b], updated[b:], want)
    for result, expected in saved:
        same(result, expected)


def main():
    if not __debug__:
        raise RuntimeError("The checks require assertions. Run without -O.")
    boundaries()
    local_edits()
    a, edits_a = generated(1)
    b, edits_b = generated(2)
    assert a != b and edits_a != edits_b
    for seed in (1, 2):
        stress(seed)
    print("All separator checks passed.")


if __name__ == "__main__":
    main()
