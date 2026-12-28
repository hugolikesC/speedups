"""Small differential checks for the shelf route report. Run with python3 -B."""

from itertools import product
from random import Random
import re

from workload import cases, merge, scan, special


def reference(data):
    """Interpret the last field of every terminated line independently."""
    *lines, unfinished = data.split(b"\n")
    groups = {b"OUT": [], b"LOW": []}
    for row, line in enumerate(lines, 1):
        item, tab, state = line.rpartition(b"\t")
        if tab and state in groups:
            groups[state].append((row, item[-24:]))

    def notice(hits):
        return len(hits), hits[0] if hits else None

    return (len(lines), notice(groups[b"OUT"]), notice(groups[b"LOW"]),
            data[:4], unfinished[-28:])


def exact(answer, wanted, depth=0):
    assert type(answer) is type(wanted) and answer == wanted, (answer, wanted)
    if type(answer) is tuple:
        assert depth < 8
        for a, b in zip(answer, wanted):
            exact(a, b, depth + 1)
    elif type(answer) is int:
        assert answer.bit_length() <= 256
    else:
        assert answer is None or type(answer) is bytes
    if not depth:
        assert len(repr(answer)) <= 8192


def check_document(data, client, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    answer = client.apply(data)
    exact(answer, expected)
    for cut in cuts:
        left, right = data[:cut], data[cut:]
        a, b = scan(left), scan(right)
        exact(a, reference(left))
        exact(b, reference(right))
        exact(merge(a, b), expected)
    return answer, expected


def check_examples():
    reader = special()
    data = b"X\tLOW\n\nY\tOUT\nZ\tLOW\nopen"
    exact(reader.apply(data), (4, (1, (3, b"Y")), (2, (1, b"X")), b"X\tLO", b"open"))
    item = b"A01-01-1\tP12345678\t0\t4"
    exact(reader.apply(item + b"\tOUT\n")[1], (1, (1, item)))
    examples = [
        b"", b"\n", b"OUT\n", b"\tOUT", b"\tOUT\n", b"\tLOW\n",
        b"\tOUT\n\tOUT\n", b"\tLOW\n\tOUT\n", b"\tLOW\r\n", data,
        b"\xff\x00\tLOW\nE\tOUT\n\tOUT", bytes(range(256)) + b"\tLOW\n",
        b"\n" * 30 + b"p" * 48 + b"\tOUT\n" + b"q" * 42 + b"\tLOW\n",
        b"abc\tOUT\n" + b"j" * 28 + b"\tLO", b"p" * 25 + b"\tLOW\n",
    ]
    for raw in examples:
        check_document(raw, reader, range(len(raw) + 1))
        # Force a marker or a preview to span more than two summaries.
        prefix = suffix = scan(b"")
        for i in range(1, len(raw) + 1):
            prefix = merge(prefix, scan(raw[i - 1:i]))
            suffix = merge(scan(raw[len(raw) - i:len(raw) - i + 1]), suffix)
            exact(prefix, reference(raw[:i]))
            exact(suffix, reference(raw[-i:]))

    pieces = (b"", b"\t", b"\n", b"OUT", b"LOW", b"LO", b"W\n", b"\tOU",
              b"T\n", b"\tLOW\n", b"\x00\tOUT\n", b"r" * 29)
    for x, y, z in product(pieces, repeat=3):
        a, b, c = scan(x), scan(y), scan(z)
        result = reference(x + y + z)
        exact(merge(merge(a, b), c), result)
        exact(merge(a, merge(b, c)), result)
        exact(reader.apply(x + y + z), result)

    # Markers span the first two block boundaries. The final row is open.
    full = (b"r" * 4094 + b"\tLOW\n").ljust(8188, b"s") + b"\tOUT\n"
    full = full.ljust(131072, b"\xff")
    check_document(full, reader, (0, 1, 4096, 8192, 65535, 131071, 131072))
    return len(pieces) ** 3


def check_routes(seed):
    payload = cases(seed)
    assert type(payload) is dict and len(payload) == 1 and cases(seed) == payload
    name, docs = next(iter(payload.items()))
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    assert type(docs) is tuple and 4 <= len(docs) <= 64
    assert all(type(d) is bytes and len(d) <= 131072 for d in docs)
    assert 80000 <= sum(map(len, docs)) <= 1600000
    assert len(docs) == 6 and docs[4] == b""
    for sheet, section in zip(docs, "ABBCDE"):
        lines = sheet.splitlines()
        if section != "D":
            assert sheet.endswith(b"\n") and len(lines) in range(1344, 1921, 192)
        for pos, line in enumerate(lines):
            shelf, item, qty, minimum, state = line.split(b"\t")
            expected = f"{section}{1 + pos // 192:02d}-{1 + pos // 8 % 24:02d}-{1 + pos % 8}"
            assert shelf == expected.encode("ascii") and re.fullmatch(rb"P[0-9]{8}", item)
            assert state == (b"OUT" if int(qty) == 0 else
                             b"LOW" if int(qty) < int(minimum) else b"OK")
            assert len(line.rsplit(b"\t", 1)[0]) <= 24
    before, after = docs[1].splitlines(), docs[2].splitlines()
    assert len(before) == len(after)
    changes = [i for i, (x, y) in enumerate(zip(before, after)) if x != y]
    assert changes and changes[0] // 24 == changes[-1] // 24

    rng = Random(seed)
    main, other = special(), special()
    saved = []
    for sheet in docs:
        cuts = {0, len(sheet), len(sheet) // 2}
        for marker in (b"\tOUT\n", b"\tLOW\n"):
            at = sheet.find(marker)
            if at >= 0:
                cuts.update(range(at, at + len(marker) + 1))
        saved.append(check_document(sheet, main, sorted(cuts)))
        check_document(sheet[::-1], other, [rng.randrange(len(sheet) + 1)])
        # Regroup adjacent pieces through several levels, preserving order.
        width = rng.choice((131, 263, 1021))
        parts = [scan(sheet[i:i + width]) for i in range(0, len(sheet), width)]
        while len(parts) > 1:
            parts = [merge(x, y) for x, y in zip(parts[::2], parts[1::2])] + (
                parts[-1:] if len(parts) % 2 else [])
        exact(parts[0] if parts else scan(b""), reference(sheet))

    for _ in range(48):
        chunks = [rng.randbytes(rng.randrange(65)) for _ in range(4)]
        raw = chunks[0] + b"\tOUT\n" + chunks[1] + b"\tLOW\n" + chunks[2] + b"\n" + chunks[3]
        saved.append(check_document(raw, main, [rng.randrange(len(raw) + 1) for _ in range(5)]))
    saved.append(check_document(docs[0], main, ()))
    for actual, expected in saved:
        exact(actual, expected)
    assert cases(seed) == payload
    print(f"Seed {seed} passed for {len(docs)} snapshots, {sum(map(len, docs))} bytes")
    return name, docs


if __name__ == "__main__":
    triples = check_examples()
    one, two = check_routes(1), check_routes(2)
    assert one[0] == two[0] and one[1] != two[1]
    print(f"Passed both groupings for {triples} triples and all split and retention checks")
