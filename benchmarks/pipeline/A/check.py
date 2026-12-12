"""Audit version lifetimes and compare every response to a full JSON dump."""

import json
from itertools import product

from adapter import make


def reference(names, output):
    rows = sorted(zip(names, output))
    text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")


class RecordingEncoder:
    """Test double. Only this audit keeps a history of all IDs ever issued."""

    def __init__(self, names):
        self.order = tuple(sorted(names))
        self.created = self.calls = 0
        self.issued = {}
        self.sent = self.snapshot = None

    def factory(self):
        self.created += 1
        assert self.created == 1
        return self

    def encode(self, table, values):
        assert type(table) is dict and type(values) is dict
        assert tuple(table) == self.order
        assert len(values) == len(table) and set(table.values()) == values.keys()
        assert all(type(i) is int and i >= 0 for i in values)
        if self.sent is not None:
            assert self.sent == self.snapshot, "a prior submission was modified"

        fresh = {}
        rows = []
        for name in sorted(table):
            version = table[name]
            assert type(version) is int
            value = values[version]
            assert value is None or type(value) in (str, int)
            if self.snapshot is not None:
                old_table, old_values = self.snapshot
                old_id = old_table[name]
                if old_values[old_id] == value:
                    assert version == old_id, "unchanged field was renumbered"
                else:
                    assert version not in self.issued, "changed field recycled an ID"
            if version in self.issued:
                assert self.issued[version] == (name, value)
            else:
                fresh[version] = (name, value)

            # Serialize all fields from scratch, independently of the row oracle.
            key = json.dumps(name, ensure_ascii=True)
            payload = json.dumps(value, ensure_ascii=True, allow_nan=False)
            rows.append(f"[{key},{payload}]")

        start = len(self.issued)
        assert set(fresh) == set(range(start, start + len(fresh)))
        self.issued.update(fresh)
        self.sent = table, values
        self.snapshot = table.copy(), values.copy()
        self.calls += 1
        return ("[" + ",".join(rows) + "]\n").encode("ascii")


class CheckedStream:
    def __init__(self, names):
        self.names = names
        self.recorder = RecordingEncoder(names)
        self.adapter = make(self.recorder.factory, names)
        assert self.recorder.created == 1 and self.recorder.calls == 0

    def __call__(self, output):
        before = self.recorder.calls
        result = self.adapter.encode(output)
        assert self.recorder.calls == before + 1
        table, values = self.recorder.sent
        assert tuple(values[table[name]] for name in self.names) == output
        assert type(result) is bytes and result == reference(self.names, output)
        return result


def edge_cases():
    empty = CheckedStream(())
    assert empty(()) == empty(()) == b"[]\n"
    single = CheckedStream(("a",))
    for x in (None, None, "", "0", 0, -1, -2, -(10**18), 10**18, None):
        single((x,))
    for wrong_width in ((), (0, 1)):
        try:
            single.adapter.encode(wrong_width)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted the wrong output width")
    single((None,))

    # The first and last names have identical escapes but different sort order.
    names = ("\U0001f600", "\ue000", "\ud83d\ude00")
    push = CheckedStream(names)
    assert push(("scalar", "mid", "pair")) == (
        b'[["\\ud83d\\ude00","pair"],["\\ue000","mid"],'
        b'["\\ud83d\\ude00","scalar"]]\n'
    )

    names = ("z", "a", "", "é", "e\u0301", "\ud800", "\udfff", "\x00\n\t\"\\")
    left, right = CheckedStream(names), CheckedStream(names)
    label = "shared\ntext" * 12
    original = (label, label, None, 0, "0", -1, "\ud800", "\U0001f600")
    first = left(original)
    other = right(tuple(reversed(original)))
    equal = label.encode("ascii").decode("ascii")
    assert equal == label
    assert left((equal, equal, *original[2:])) == first
    left((0, label, label, None, "0", -2, "\udfff", "\ud83d\ude00"))
    right((None,) * len(names))
    left(tuple(reversed(original)))
    left((0,) * len(names))
    assert left(original) == first
    assert right(tuple(reversed(original))) == other


def transitions():
    names = ("beta", "gamma", "alpha")
    submit = CheckedStream(names)
    states = list(product((None, 0, "0"), repeat=len(names)))
    saved = []
    for start in states:
        for end in states:
            submit(start)
            saved.append((submit(end), end))
    assert all(wire == reference(names, end) for wire, end in saved)
    return len(saved)


def churn():
    submit = CheckedStream(("d", "c", "b", "a"))
    for i in range(1024):
        submit((i, "same", None, str(i % 3)))
    issued = len(submit.recorder.issued)
    assert issued == 4 + 2 * 1023
    return issued


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run check.py with assertions enabled")
    edge_cases()
    count = transitions()
    issued = churn()
    print(f"OK - edge cases, {count} ordered transitions, "
          f"{issued} IDs issued across 1024 replacement frames")
