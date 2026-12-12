"""Independent full-output and adapter state checks for fixed-name scalar replies."""
from itertools import permutations, product
import json
from pathlib import Path
import sys

PIPE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PIPE), str(PIPE / "A"), str(PIPE.parents[1])]
from adapter import make
from speedups import SnapshotEncoder
from writers import Whole, Unchanged, Fragments, Blocks

# The first and third names are unequal but have identical ASCII JSON escapes.
SPECIAL = ("\U00010000", "\ue000", "\ud800\udc00", "\0")
GOLDEN = b'[["\\u0000",3],["\\ud800\\udc00",2],["\\ue000",1],["\\ud800\\udc00",0]]\n'
CONTROLS = "".join(map(chr, range(32)))
TEXT = SPECIAL + ("", "null", "0", "[]", '"', "\\", "\\u0000", "\ud800", "\udfff", "\udc00\ud800",
                  "\U0010ffff", "\udbff\udfff", "\x7f\x80", "\u2028\u2029", CONTROLS, "é", "e\u0301")
SCALARS = (None, -10**18, -1, 0, 1, 10**18, str(10**18)) + TEXT
SIZES = (0, 1, 2, 3) + tuple(k + d for k in (8, 16, 24, 32, 64, 128, 256) for d in (-1, 0, 1))


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def reference(names, row):
    by_name = dict(zip(names, row))
    require(len(by_name) == len(names) == len(row), "invalid fixture")
    pairs = [[k, by_name[k]] for k in sorted(by_name)]
    return (json.dumps(pairs, ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


class Backend:
    """Keep prior arguments alive, and use a real encoder downstream."""
    def __init__(self, names):
        self.encoder = SnapshotEncoder()
        self.names, self.sorted_names = names, tuple(sorted(names))
        self.calls = 0
        self.active, self.seen, self.saved = {}, set(), []

    def encode(self, table, values):
        self.calls += 1
        if not self.saved or table is not self.saved[-1][0] or values is not self.saved[-1][1]:
            self.saved.append((table, values, table.copy(), values.copy()))
        return self.encoder.encode(table, values)

    def audit(self, row, step):
        require(self.calls == step + 1, "unexpected backend call count")
        table, values, _, _ = self.saved[-1]
        require(tuple(table) == self.sorted_names, "missing, extra or unordered names")
        require(len(values) == len(row) and set(table.values()) == values.keys(), "inactive IDs")
        for i, (k, value) in enumerate(zip(self.names, row)):
            v = table[k]
            require(type(v) is int and v >= 0 and (step != 0 or v == i), "invalid version")
            require(type(values[v]) is type(value) and values[v] == value, "wrong scalar")
            if k in self.active and self.active[k][0] == value:
                require(self.active[k][1] == v, "unchanged value got a new ID")
            else:
                require(v not in self.seen, "changed value reused an ID")
                self.seen.add(v)
            self.active[k] = (value, v)

    def finish(self):
        for table, values, old_table, old_values in self.saved:
            require(table == old_table and values == old_values, "earlier mapping changed")


def reject_lengths(writer, backend, n):
    before = backend.calls
    for length in (n + 1, n - 1):
        if length < 0:
            continue
        try:
            writer.encode((None,) * length)
        except ValueError:
            pass
        else:
            raise AssertionError("adapter accepted a wrong length")
    require(before == backend.calls, "invalid length reached backend")


def exercise(names, rows):
    backend = Backend(names)
    adapted = make(lambda: backend, names)
    methods = (Whole(names), Unchanged(names), Fragments(names), Blocks(names), adapted)
    count = 0
    for step, row in enumerate(rows):
        if step in (0, 2):
            reject_lengths(adapted, backend, len(names))
        expected = reference(names, row)
        for writer in methods:
            got = writer.encode(row)
            require(type(got) is bytes and got == expected, (type(writer).__name__, len(names), step))
        backend.audit(row, step)
        count += 1
    backend.finish()
    return count


def transitions():
    # Every ordered pair occurs consecutively, including equality and reversion.
    for a, b in product(SCALARS, repeat=2):
        yield (a,)
        yield (b,)


def reorders(names):
    values = dict(zip(SPECIAL, range(4)))
    row = tuple(values[k] for k in names)
    require(reference(names, row) == GOLDEN, "literal order or spelling")
    yield row
    yield tuple(reversed(row))
    yield row
    yield tuple(SPECIAL)
    yield (SPECIAL[2], SPECIAL[1], SPECIAL[0], SPECIAL[3])  # Same bytes, two fresh IDs.
    yield row


def edits(names):
    n = len(names)
    positions = sorted(range(n), key=names.__getitem__)
    base = tuple(f"original/{i}" for i in range(n))
    yield (None,) * n
    yield base
    yield base
    yield tuple(("!" + v)[1:] for v in base)
    working = list(base)
    for rank, i in enumerate(positions):
        if n <= 33 or rank % 8 in (0, 7) or rank == n - 1:
            working[i] = SCALARS[rank % len(SCALARS)]
            yield tuple(working)
            working[i] = base[i]
            yield base
    # Swap the two neighbors across every full block boundary in sorted order.
    for j in range(8, n, 8):
        a, b = positions[j - 1:j + 1]
        working[a], working[b] = working[b], working[a]
        yield tuple(working)
    shared = '"\\\0\udfff' * 16
    aliases = tuple(shared if i % 3 else None for i in range(n))
    yield aliases
    yield aliases[1:] + aliases[:1]
    yield tuple(reversed(aliases))
    yield (None,) * n
    yield base


def main():
    documents = exercise(("\udfff\u2028",), transitions())
    for names in permutations(SPECIAL):
        documents += exercise(names, reorders(names))
    for n in SIZES:
        labels = TEXT + tuple(f"row/{i:03d}" for i in range(n))
        names = labels[:n][::-1]
        documents += exercise(names, edits(names))
    print(f"Four writers and the adapter matched {documents:,} documents each."
          f" Checked all {len(SCALARS)**2} scalar transitions, 24 label orders and {len(SIZES)} sizes.")


if __name__ == "__main__":
    main()
