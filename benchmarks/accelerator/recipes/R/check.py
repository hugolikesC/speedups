"""Verify workshop decisions on full documents and minimal byte edits."""

import re

import example
from speedups.accelerator import Accelerator


IDLE = (0, None, "idle")
READY = (0, (), "release batch")
BIN = (1, ("bin",), "finish latest request")
TOOL = (1, ("tool",), "finish latest request")
BOTH = (1, ("bin", "tool"), "finish latest request")


def check_reply(result, length):
    assert type(result) is tuple and len(result) == length
    assert len(repr(result)) < 2**20
    for row in result:
        assert type(row) is tuple and len(row) == 3
        count, missing, action = row
        assert type(count) is int and count >= 0 and type(action) is str
        if missing is not None:
            assert type(missing) is tuple and all(type(value) is str for value in missing)
            assert missing in ((), ("bin",), ("tool",), ("bin", "tool"))
        else:
            assert row == IDLE


def compare(payload, expected=None):
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    assert all(type(document) is bytes for document in payload)
    original = repr(payload)
    assert len(original) < 2 * 2**20
    direct = example.direct(payload)
    check_reply(direct, len(payload))
    if expected is not None:
        assert direct == expected
    for engine in (Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True), Accelerator()):
        result = example.integrated(engine, payload)
        check_reply(result, len(payload))
        assert result == direct
    assert original == repr(payload)
    return direct


def hand():
    first = b"M|plywood"
    located = first + b"\r\nB|A-09"
    ready = located + b"\nT|sander"
    reopened = ready + b"\nb|A-09"
    two = reopened + b"\nM|cord\nT|loom"
    rows = (
        (b"", IDLE),
        (b"B|C-02\nT|loom\n#|M|note\nM", IDLE),
        (first, BOTH),
        (located, TOOL),
        (located + b"\nT", TOOL),
        (located + b"\nT?sander", TOOL),
        (ready, READY),
        (located + b"T|sander", TOOL),
        (ready, READY),
        (ready, READY),
        (ready + b"\nT|sander\nB|A-11\n", READY),
        (reopened, BIN),
        (reopened + b"\nt|sander", BOTH),
        (two, (2, ("bin",), "review earlier requests")),
        (two + b"\nB|C-05", (1, (), "review earlier requests")),
        (ready + b"\nM|cord\nT|loom\nB|C-05", READY),
        (b"M|\xff\x00B|label\nT|loom", BIN),
        (b"", IDLE),
    )
    compare(tuple(x for x, _ in rows), tuple(y for _, y in rows))
    # Try every command with no request, both missing, just one missing
    # and neither missing. Include literal command text inside each label.
    bases = (b"", first, located, first + b"\nT|saw", ready)
    commands = (b"M", b"B", b"T", b"b", b"t")
    compare(tuple(head + b"\n" + op + b"|note M|B|T|" for head in bases for op in commands))


def seams():
    # Keep a long suffix whose bin event sees different incoming states.
    prefix = b"M|canvas\n#|" + b"x" * 2035 + b"\n"
    suffix = b"loom\n#|" + b"z" * 3100 + b"\nB|C-11"
    valid = prefix + b"T|" + suffix
    broken = prefix + b"T?" + suffix
    merged = prefix[:-1] + b"T|" + suffix
    payload = (valid, broken, valid, merged, valid, valid + b"\nt|loom",
               valid + b"\nt|loom\nT|bench", valid)
    compare(payload, (READY, TOOL, READY, TOOL, READY, TOOL, READY, READY))
    assert edit_sizes(payload) == (18, 18)


def edit_sizes(payload):
    engine = Accelerator()
    removed = inserted = 0
    for old, new in zip(payload, payload[1:]):
        a, b, p, q = engine.bounds(old, new)
        assert 0 <= a <= b <= len(old) and 0 <= p <= q <= len(new)
        assert a == p and old[:a] == new[:p] and old[b:] == new[q:]
        assert old[:a] + new[p:q] + old[b:] == new
        assert a == min(len(old), len(new)) or old[a] != new[p]
        assert a == b or p == q or old[b - 1] != new[q - 1]
        removed += b - a
        inserted += q - p
    return removed, inserted


def main():
    label = example.label()
    assert type(label) is str and re.fullmatch("[A-Za-z0-9 -]{1,70}", label)
    hand()
    seams()
    one, two = example.inputs(1), example.inputs(2)
    for seed, streams in ((1, one), (2, two)):
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            assert one[name] != two[name]
            size = sum(map(len, payload))
            assert 40 * 1024 <= size <= 300 * 1024
            assert len(repr(payload)) < 250 * 1024
            result = compare(payload)
            print(seed, name, "frames", len(payload), "bytes", size,
                  "repr", len(repr(payload)), "distinct replies", len(set(result)),
                  "removed and inserted", edit_sizes(payload))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    main()
