"""Check immutable JSON snapshots and count byte assembly work without clocks."""

from collections import Counter
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from itertools import compress, product
import json
from operator import itemgetter, ne
from pathlib import Path
from sys import argv


def load(root):
    # Import only the reviewed, self-contained implementation.
    source = Path(root) / "speedups" / "snapshots.py"
    spec = spec_from_file_location("snapshot_subject", source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SnapshotEncoder


def oracle(table, values):
    rows = [[name, values[table[name]]] for name in sorted(table)]
    text = json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return text.encode("ascii") + b"\n"


class Offsets:
    """Fenwick sums of row lengths in bytes, excluding the fixed terminator."""

    def __init__(self, parts, counts):
        self.counts = counts
        n = len(parts) // 2
        tree = [0] + [len(parts[2*i]) + len(parts[2*i+1]) for i in range(n)]
        counts["index_build"] += n
        for i in range(1, n + 1):
            parent = i + (i & -i)
            if parent <= n:
                tree[parent] += tree[i]
                counts["index_build"] += 1
        self.tree = tree

    def prefix(self, stop):
        size = 0
        while stop:
            self.counts["index_read"] += 1
            size += self.tree[stop]
            stop &= stop - 1
        return size

    def adjust(self, left, deltas):
        """Apply a contiguous run using its prefix sums of signed length changes."""
        right = left + len(deltas) - 1
        i = left + 1
        while i < len(self.tree):
            # Node i covers zero-based rows [i - lowbit(i), i).
            width = i & -i
            start = max(0, i - width - left)
            stop = min(i, right) - left
            diff = deltas[stop] - deltas[start]
            self.counts["index_visit"] += 1
            if diff:
                self.tree[i] += diff
                self.counts["index_write"] += 1
            # Beyond the run only ancestors of its last row intersect it.
            i += 1 if i < right else width


class Coalesced:
    """Experimental byte layout for a single stream of stable version IDs."""

    def __init__(self):
        self.counts = Counter()
        self.dump = json.JSONEncoder(ensure_ascii=True, allow_nan=False,
                                     separators=(",", ":")).encode
        self.clear()

    def clear(self):
        self.names = self.ids = ()
        self.parts = []
        self.refs = {}
        self.pool = {}
        self.pick = self.offsets = None
        self.output = b"[]\n"

    def _acquire(self, version, values):
        if version not in self.pool:
            payload = self.dump(values[version]).encode("ascii")
            self.counts["payload_encodes"] += 1
            self.counts["fragment_bytes"] += len(payload)
            self.pool[version] = payload
            self.refs[version] = 0
        self.refs[version] += 1
        return self.pool[version]

    def _join(self, blocks):
        self.counts["joins"] += 1
        self.counts["blocks"] += len(blocks)
        self.output = b"".join(blocks)
        self.counts["output_bytes"] += len(self.output)

    def _build(self, table, values):
        self.clear()
        self.names = tuple(sorted(table))
        self.ids = tuple(table[name] for name in self.names)
        if len(self.ids) > 1:
            self.pick = itemgetter(*self.names)
        for i, (name, version) in enumerate(zip(self.names, self.ids)):
            head = ("[[" if not i else "],[") + self.dump(name) + ","
            header = head.encode("ascii")
            self.counts["fragment_bytes"] += len(header)
            self.parts.extend((header, self._acquire(version, values)))
        self.parts.append(b"]]\n")
        self.offsets = Offsets(self.parts, self.counts)
        self._join(self.parts)
        return self.output

    def _patch(self, ids, values):
        edits = list(compress(range(len(ids)), map(ne, self.ids, ids)))
        self.counts["id_changes"] += len(edits)
        windows = []
        last = -2
        for i in edits:
            slot = 2 * i + 1
            old = self.parts[slot]
            new = self._acquire(ids[i], values)
            self.parts[slot] = new
            # Python object equality is insufficient for JSON member order
            # and for the distinction between true and 1.
            if old == new:
                continue
            self.counts["row_changes"] += 1
            if i != last + 1:
                windows.append((i, [0]))
            sums = windows[-1][1]
            sums.append(sums[-1] + len(new) - len(old))
            last = i

        # Hold old versions until moves and swaps have acquired their targets.
        for i in edits:
            v = self.ids[i]
            self.refs[v] -= 1
            if not self.refs[v]:
                del self.refs[v], self.pool[v]
        self.ids = ids
        if not windows:
            self.counts["same_encoding"] += 1
            return self.output

        self.counts["runs"] += len(windows)
        if 2 * sum(len(sums) - 1 for _, sums in windows) >= len(ids):
            self.offsets = Offsets(self.parts, self.counts)
            self._join(self.parts)
            return self.output

        # Every boundary must refer to the old byte string. Defer all changes
        # to the index until every borrowed interval has been selected.
        view = memoryview(self.output)
        blocks = []
        cursor = 0
        for left, sums in windows:
            right = left + len(sums) - 1
            start = self.offsets.prefix(left)
            if cursor < start:
                blocks.append(view[cursor:start])
            blocks.extend(self.parts[2 * left:2 * right])
            cursor = self.offsets.prefix(right)
        blocks.append(view[cursor:])  # Includes the closing brackets and LF.
        for left, sums in windows:
            if any(sums):  # A zero net change can still move interior boundaries.
                self.offsets.adjust(left, sums)
        self._join(blocks)
        return self.output

    def encode(self, table, values):
        try:
            if not table:
                self.clear()
                return self.output
            if len(table) != len(self.ids):
                return self._build(table, values)
            try:
                ids = self.pick(table) if self.pick else (table[self.names[0]],)
            except KeyError:
                return self._build(table, values)
            if self.ids == ids:
                return self.output
            return self._patch(ids, values)
        except BaseException:
            self.clear()
            raise


def check_index(model, table):
    assert model.refs == Counter(table.values())
    assert model.refs.keys() == model.pool.keys()
    if not table:
        assert model.offsets is None and not model.parts
        return
    cumulative = [0]
    for i, version in enumerate(model.ids):
        head, value = model.parts[2*i:2*i+2]
        assert value == model.pool[version]
        cumulative.append(cumulative[-1] + len(head) + len(value))
        start = i + 1 - ((i + 1) & -(i + 1))
        assert model.offsets.tree[i + 1] == cumulative[-1] - cumulative[start]
    assert cumulative[-1] + len(model.parts[-1]) == len(model.output)


def compare(public, model, table, values, keep):
    wanted = oracle(table, values)
    before = (tuple(table.items()), json.dumps(values, ensure_ascii=True))
    for encoder in (public, model):
        reply = encoder.encode(table, values)
        assert type(reply) is bytes and reply == wanted, (type(encoder), table, reply, wanted)
        assert before == (tuple(table.items()), json.dumps(values, ensure_ascii=True))
        keep.append((reply, wanted))
    check_index(model, table)
    return len(wanted)


def retained(keep):
    assert all(type(reply) is bytes and reply == wanted for reply, wanted in keep)


def exhaustive(subject):
    """All pairs of small layouts, including absent names and shared IDs."""
    names = ("", "\n\"", "\u03bb")
    catalog = {0: None, 1: [True, 1, {"t": "é"}], 2: "longer\\\0"}
    layouts = [dict((k, v) for k, v in zip(names, state) if v is not None)
               for state in product((None, 0, 1, 2), repeat=3)]
    public, model = subject(), Coalesced()
    for a, b in product(layouts, repeat=2):
        public.clear()
        model.clear()
        keep = []
        for table in (a, b):
            values = {i: catalog[i] for i in table.values()}
            compare(public, model, table, values, keep)
        retained(keep)
    print("layout pairs", len(layouts) ** 2)

    # All change masks on a non-power-of-two layout in one continuous stream.
    # Opposite length changes sometimes cancel at the end but move the middle.
    names = tuple(f"slot-{i}" for i in range(9))
    data = {2*i + side: str(i) * (1 + ((i + side) % 2) * 7)
            for i in range(9) for side in (0, 1)}
    table = {name: 2*i for i, name in enumerate(names)}
    keep = []
    public.clear()
    model.clear()
    compare(public, model, table, {v: data[v] for v in table.values()}, keep)
    for mask in range(1 << len(names)):
        for i, name in enumerate(names):
            if mask & (1 << i):
                table[name] ^= 1
        compare(public, model, table, {v: data[v] for v in table.values()}, keep)
    retained(keep)
    print("change masks", 1 << len(names))


def transitions(subject):
    """Variable sizes, serializer-sensitive values, runs, resets and failures."""
    public, model = subject(), Coalesced()
    names = ["", "x", "\x00", '"\\', "\udfff", "\U0001f9ed", "\ud83e\udded",
             "a\u0301", "á", "北", "a\nb"] + [f"path/{i:02d}" for i in range(14)]
    table = {name: i for i, name in enumerate(names)}
    catalog = {i: ["\n" * (i % 5), {"n": i}] for i in table.values()}
    catalog.update({0: {"z": True, "a": None}, 1: False, 2: "\U0001f9ed",
                    100: {"a": None, "z": True}, 101: 0, 102: "\ud83e\udded",
                    103: {"a": None, "z": 1}, 104: [], 105: None, 2**90: -(2**100)})
    keep = []

    def visit():
        current = {v: deepcopy(catalog[v]) for v in table.values()}
        compare(public, model, table, current, keep)

    visit()
    table.update({"": 100, "x": 101, "\x00": 102})
    visit()
    table[""] = 103
    visit()
    table["x"], table[""] = table[""], table["x"]
    visit()
    table["x"] = table[""] = table["\x00"] = 2**90
    visit()
    for new, old in zip(("prefix", "zz", "\uffff"), ("x", "", "\x00")):
        table[new] = table.pop(old)
    visit()
    for name in sorted(table)[:8]:
        del table[name]
    visit()
    table.update({f"added/{i}": 104 + i % 2 for i in range(9)})
    visit()
    shuffled = tuple(reversed(tuple(table.items())))
    table.clear()
    table.update(shuffled)
    visit()

    # Moving intervals cross many power-of-two boundaries, including both ends.
    ordered = sorted(table)
    for step, (start, width) in enumerate(((0, 3), (2, 9), (8, 5), (13, 6),
                                           (1, 11), (25, 1), (0, 1), (5, 10))):
        for offset in range(width):
            version = 1000 + 100 * step + offset
            catalog[version] = {"text": "Ω" * ((offset + step) % 8), "ok": step % 2 == 0}
            table[ordered[start + offset]] = version
        visit()

    for i, key in enumerate(ordered):
        catalog[3000 + i] = i
        table[key] = 3000 + i
    visit()
    assert public._parts is None
    table[ordered[0]] = 105
    visit()
    table.clear()
    visit()
    table["single"] = 100
    visit()
    table["replacement"] = table.pop("single")
    visit()
    public.clear()
    model.clear()
    catalog[100] = {"reassigned": True}
    visit()

    loop = []
    loop.append(loop)
    for exc, invalid in ((KeyError, {}), (TypeError, {5: object()}), (ValueError, {5: loop})):
        public.clear()
        model.clear()
        compare(public, model, {"a": 0, "b": 1, "c": 2, "d": 3}, dict(enumerate(range(4))), keep)
        for encoder in (public, model):
            try:
                encoder.encode({"a": 4, "b": 1, "c": 2, "d": 5},
                               {1: 1, 2: 2, 4: "changed", **invalid})
            except exc:
                pass
            else:
                raise AssertionError(("expected", exc))
        compare(public, model, {"a": 0, "b": 1, "c": 2, "d": 3},
                {0: "fresh", 1: False, 2: [3], 3: {}}, keep)
    loop.clear()
    retained(keep)
    print("transition replies", len(keep) // 2, "failure types", 3)


def scenario(subject, shape):
    """Compare actual assembled lengths for equal-sized stream shapes."""
    public, model = subject(), Coalesced()
    n, width = 128, 8
    names = tuple(f"item/{i:03d}" for i in range(n))
    table = dict(zip(names, range(n)))
    values = {i: {"slot": f"{i:03d}", "note": "x" * 64} for i in range(n)}
    keep = []
    baseline, flat = Counter(), Counter()
    old = None
    for step in range(-1, n // width):
        if step >= 0 and shape == "swaps":
            x, y = names[width * step:width * step + 2]
            table[x], table[y] = table[y], table[x]
        elif step >= 0:
            for j in range(width):
                i = step + (n // width) * j if shape == "scattered" else width * step + j
                slot = names[i]
                data = values.pop(table[slot])
                version = n + i
                table[slot] = version
                if shape == "renumbered":
                    values[version] = deepcopy(data)
                else:
                    values[version] = {"slot": data["slot"], "note": "y" * (59 + 2*j)}
        prior_joins = model.counts["joins"]
        size = compare(public, model, table, values, keep)
        # On these streams the reviewed code takes the fragment path every
        # time. Its final str.join and ASCII conversion each write size units.
        assert old != table and public._parts is not None
        baseline["joins"] += 1
        baseline["text_units"] += size
        baseline["output_bytes"] += size
        baseline["blocks"] += len(public._parts)
        # The initial IDs are distinct. In updates every ID is fresh, or
        # the two-slot swap uses the branch without an old-version index.
        if old is None:
            baseline["payload_encodes"] += n
        else:
            changed = [table[key] for key in names if old[key] != table[key]]
            assert len(changed) == len(set(changed))
            assert len(changed) == 2 or set(changed).isdisjoint(old.values())
            baseline["payload_encodes"] += len(changed)
        if prior_joins != model.counts["joins"]:
            # Isolate coalescing from the byte-equality and payload cache wins.
            ungrouped = b"".join(model.parts)
            assert ungrouped == model.output
            flat["blocks"] += len(model.parts)
            flat["output_bytes"] += len(ungrouped)
        old = table.copy()
    retained(keep)
    assert baseline["blocks"] == (2 * n + 1) * (1 + n // width)
    counts = model.counts
    assert counts["id_changes"] == (2 * (n // width) if shape == "swaps" else n)
    assert flat["output_bytes"] == counts["output_bytes"]
    if shape == "renumbered":
        assert counts["same_encoding"] == n // width and counts["joins"] == 1
    else:
        assert counts["output_bytes"] == baseline["output_bytes"]
    print(shape, "public", dict(baseline), "flat bytes", dict(flat), "coalesced", dict(counts))


def main(root):
    subject = load(root)
    exhaustive(subject)
    transitions(subject)
    for shape in ("contiguous", "scattered", "renumbered", "swaps"):
        scenario(subject, shape)
    print("PASS")


if __name__ == "__main__":
    if len(argv) != 2:
        raise SystemExit("Supply the repository root as the only argument.")
    main(argv[1])
