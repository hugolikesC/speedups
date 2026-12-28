"""Small independent checks for byte geometry and callback accounting."""

from itertools import product
from random import Random
import sys
from weakref import ref

from analysis import account, describe


def integers(result):
    assert type(result) is dict
    assert all(type(k) is str and type(v) is int and v >= 0 for k, v in result.items())


def best_edges(old, new):
    # Enumerate all non-overlapping ways to leave both ends alone.
    n = min(len(old), len(new))
    _, p, s = max((p + s, p, s)
                  for p in range(n + 1) if old[:p] == new[:p]
                  for s in range(n - p + 1)
                  if old[len(old) - s:] == new[len(new) - s:])
    return p, s


def locality(spans, prefix):
    gaps, overlaps, travel = [], [], []
    for (a, _, c), (b, d, _) in zip(spans, spans[1:]):
        gaps.append(min(abs(x - y) for x in range(a, c + 1) for y in range(b, d + 1)))
        overlaps.append(len(set(range(a, c)) & set(range(b, d))))
        travel.append(abs(a - b))
    stats = dict(pairs=len(gaps), touching_pairs=gaps.count(0),
                 overlap_pairs=sum(bool(n) for n in overlaps), overlap_bytes=sum(overlaps),
                 gap_bytes=sum(gaps), max_gap_bytes=max(gaps, default=0),
                 start_travel_bytes=sum(travel))
    return {prefix + name: value for name, value in stats.items()}


def reference(initial, edits):
    doc = initial
    lengths = [len(doc)]
    raw, effective = [], []
    removed, inserted, left, right, widths, shifted, unused = [], [], [], [], [], [], []
    for start, stop, data in edits:
        old = doc
        doc = old[:start] + data + old[stop:]
        lengths.append(len(doc))
        removed.append(stop - start)
        inserted.append(len(data))
        raw.append((start, stop, start + len(data)))
        # Locate surviving bytes by their old indices, regardless of content.
        ids = list(range(len(old)))
        ids[start:stop] = [None] * len(data)
        shifted.append(sum(i is not None and i != j for j, i in enumerate(ids)))
        p, s = best_edges(old[start:stop], data)
        left.append(p)
        right.append(s)
        widths.append(max(len(data), stop - start) - p - s)
        if old == doc:
            unused.append(len(doc))
        else:
            effective.append((start + p, stop - s, start + len(data) - s))

    sizes = list(zip(removed, inserted))
    cuts = [(a, b, n) for (a, b, _), n in zip(edits, lengths)]
    total = sum(left) + sum(right)
    out = dict(
        edits=len(edits), replies=len(lengths), initial_bytes=len(initial),
        final_bytes=len(doc), min_length=min(lengths), peak_length=max(lengths),
        empty_documents=lengths.count(0), whole_rescan_bytes=sum(lengths),
        no_op_edits=len(unused), no_op_rescan_bytes=sum(unused),
        effective_edits=len(effective), empty_edits=sizes.count((0, 0)),
        replacements=sum(x > 0 and y > 0 for x, y in sizes),
        equal_length_replacements=sum(x == y > 0 for x, y in sizes),
        growing_replacements=sum(0 < x < y for x, y in sizes),
        shrinking_replacements=sum(0 < y < x for x, y in sizes),
        insertions=sum(x == 0 < y for x, y in sizes),
        deletions=sum(y == 0 < x for x, y in sizes),
        front_edits=sum(a == 0 for a, _, _ in cuts),
        end_edits=sum(b == n for _, b, n in cuts),
        whole_edits=sum(a == 0 and b == n for a, b, n in cuts),
        inserted_bytes=sum(inserted), removed_bytes=sum(removed),
        max_inserted_bytes=max(inserted, default=0), max_removed_bytes=max(removed, default=0),
        untouched_prefix_bytes=sum(a for a, _, _ in cuts),
        untouched_suffix_bytes=sum(n - b for _, b, n in cuts),
        shifted_suffix_bytes=sum(shifted), trimmed_prefix_bytes=sum(left),
        trimmed_suffix_bytes=sum(right), changed_old_bytes=sum(removed) - total,
        changed_new_bytes=sum(inserted) - total, changed_width_bytes=sum(widths),
        max_changed_width=max(widths, default=0))
    out.update(locality(raw, "raw_"))
    out.update(locality(effective, "effective_"))
    return out


class Forbidden:
    __hash__ = None

    def __call__(self, *args):
        raise AssertionError("describe called a callback")


def verify(initial, edits):
    saved = edits.copy()
    stats = describe((initial, Forbidden(), Forbidden(), edits))
    integers(stats)
    assert edits == saved
    assert stats == reference(initial, edits)
    assert stats["whole_rescan_bytes"] == (len(initial) + stats["inserted_bytes"]
                                            + stats["untouched_prefix_bytes"]
                                            + stats["untouched_suffix_bytes"])
    return stats


def geometry():
    verify(b"", [])
    verify(b"", [(0, 0, b""), (0, 0, b"\xff\x00"), (0, 2, b"")])
    a = verify(b"aaaa", [(0, 4, b"aaa"), (0, 3, b"aba"), (0, 3, b"aba"),
                         (2, 2, b""), (1, 2, b"bxb")])
    assert (a["whole_rescan_bytes"], a["no_op_edits"], a["changed_width_bytes"]) == (21, 2, 4)
    b = verify(b"abcdef", [(1, 1, b"XYZ"), (4, 6, b""), (5, 6, b"E"), (4, 6, b"DE")])
    assert (b["raw_gap_bytes"], b["raw_overlap_bytes"], b["shifted_suffix_bytes"]) == (1, 1, 8)
    assert b["effective_overlap_bytes"] == 0
    c = verify(b"0123456789", [(0, 10, b"X123456789"), (0, 10, b"X123456789"),
                               (0, 10, b"X12345678Y")])
    assert c["raw_overlap_bytes"] == 20 and c["effective_gap_bytes"] == 8
    assert c["changed_width_bytes"] == 2 and c["no_op_edits"] == 1
    wide = bytes(range(256)) * 4
    payload = wide[:499] + b"\x00\x00" + wide[500:]
    d = describe((wide, Forbidden(), Forbidden(), [(0, 1024, payload)]))
    assert (d["trimmed_prefix_bytes"], d["trimmed_suffix_bytes"]) == (499, 524)
    assert (d["changed_old_bytes"], d["changed_new_bytes"]) == (1, 2)

    words = [bytes(w) for n in range(4) for w in product((0, 255), repeat=n)]
    for doc in words:
        for a in range(len(doc) + 1):
            for b in range(a, len(doc) + 1):
                for data in words:
                    verify(doc, [(a, b, data)])
    for seed in (1, 2):
        rng = Random(seed)
        initial = doc = rng.randbytes(12)
        edits = []
        for _ in range(64):
            a = rng.randrange(len(doc) + 1)
            b = rng.randrange(a, len(doc) + 1)
            data = rng.choice((doc[a:b], rng.randbytes(rng.randrange(8)), b"", doc[a:b] + b"x"))
            edits.append((a, b, data))
            doc = doc[:a] + data + doc[b:]
        verify(initial, edits)


class _Opaque:
    __slots__ = ("payload", "__weakref__")
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "payload", data)

    def _trap(self, *args):
        raise AssertionError("a summary was inspected or mutated")

    __eq__ = __bool__ = __iter__ = __repr__ = __add__ = _trap
    __setattr__ = __len__ = __getitem__ = _trap


class Scanner:
    __hash__ = None

    def __call__(self, data, /):
        assert type(data) is bytes
        return _Opaque(data)


class Merger:
    __hash__ = None

    def __init__(self):
        self.pairs = []
        self.refs = []

    def __call__(self, a, b, /):
        # Only these application callbacks understand the test payloads.
        assert all(r() is not None for r in self.refs)
        self.pairs.append((a.payload, b.payload))
        reply = _Opaque(a.payload + b.payload)
        self.refs.append(ref(reply))
        return reply


class Split:
    def __init__(self, doc, scan, merge):
        self.doc, self.scan, self.merge = doc, scan, merge
        self.identity = scan(b"")

    def value(self):
        return self.merge(self.identity, self.scan(self.doc))

    def replace(self, start, stop, data):
        self.doc = self.doc[:start] + data + self.doc[stop:]
        return self.merge(self.scan(self.doc[:1]), self.scan(self.doc[1:]))


class Cached:
    def __init__(self, doc, scan, merge):
        self.doc, self.scan = doc, scan
        self.current = scan(doc)

    def value(self):
        return self.current

    def replace(self, start, stop, data):
        updated = self.doc[:start] + data + self.doc[stop:]
        if updated != self.doc:
            self.current = self.scan(updated)
            self.doc = updated
        return self.current


class Constant:
    """Specialized control for a summary that is always None."""

    def __init__(self, doc, scan, merge):
        pass

    def value(self):
        return None

    def replace(self, start, stop, data):
        return None


def accounting():
    edits = [(1, 1, b""), (0, 3, b""), (0, 0, b"XY")]
    merger = Merger()
    counts = account(Split, (b"abc", Scanner(), merger, edits))
    integers(counts)
    assert merger.pairs == [(b"", b"abc"), (b"a", b"bc"), (b"", b""), (b"X", b"Y")]
    if sys.implementation.name == "cpython":
        assert all(r() is None for r in merger.refs)
    fields = ("scan_calls", "scanned_bytes", "largest_scan_bytes", "empty_scan_calls", "merge_calls")
    for prefix, expected in [("", (8, 8, 3, 3, 4)), ("make_", (1, 0, 0, 1, 0)),
                             ("value_", (1, 3, 3, 0, 1)), ("setup_", (2, 3, 3, 1, 1)),
                             ("edit_", (6, 5, 2, 2, 3))]:
        assert tuple(counts[prefix + k] for k in fields) == expected
    assert (counts["edits"], counts["replies"]) == (3, 4)
    assert (counts["peak_edit_scan_calls"], counts["peak_edit_scanned_bytes"],
            counts["peak_edit_merge_calls"]) == (2, 3, 1)
    sample = (b"abc", lambda data: None, lambda a, b: None, edits)
    assert account(Split, sample) == counts
    cached = account(Cached, sample)
    assert cached["scan_calls"] == 3 and cached["scanned_bytes"] == 5
    assert cached["no_scan_edits"] == cached["no_callback_edits"] == 1
    assert cached["merge_calls"] == 0 and cached["no_merge_edits"] == 3
    assert account(Split, sample) == counts
    bypass = account(Constant, sample)
    assert bypass["scan_calls"] == bypass["merge_calls"] == bypass["scanned_bytes"] == 0
    assert bypass["no_callback_edits"] == 3 and bypass["replies"] == 4
    empty = account(Cached, (b"", Scanner(), Merger(), []))
    assert empty["replies"] == empty["empty_scan_calls"] == empty["setup_scan_calls"] == 1
    assert empty["edit_scan_calls"] == empty["largest_scan_bytes"] == 0


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    geometry()
    accounting()
    print("Splice geometry, locality, callback accounting and opaque reply checks passed.")
