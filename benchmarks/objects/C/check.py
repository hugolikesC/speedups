"""Independent whole-record checks for the offline stream description."""

from itertools import groupby
import json
from random import Random

from analysis import describe


def encode(record):
    return json.dumps(record, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def scalar(value):
    # Strip the wrapper {"":...} from a serialized dictionary.
    return encode({"": value})[4:-1]


def fractions(part, total):
    return (part * 10**6) // total if total else 0


def reference(rows):
    # Small, deliberately simple oracle. Keep whole documents and search
    # for exact one-field fragments independently of key-based matching.
    documents = [encode(row) for row in rows]
    widths = list(map(len, rows))
    fields = sum(widths)
    names = [key for row in rows for key in row]
    values = [v for row in rows for v in row.values()]
    strings = [v for v in values if type(v) is str]
    pairs = list(zip(rows, rows[1:]))
    first = rows[0] if rows else {}
    sizes = [sum(len(scalar(v)) for v in row.values()) for row in rows]
    same_docs = [b for a, b in zip(documents, documents[1:]) if a == b]
    unique = set(documents)
    wire = sum(map(len, documents))
    syntax = sum(2 + n + max(0, n - 1) for n in widths)

    common = [(a, b, k) for a, b in pairs for k in b if k in a]
    changes = [(a[k], b[k]) for a, b, k in common
               if type(a[k]) is not type(b[k]) or a[k] != b[k]]
    added = [b[k] for a, b in pairs for k in b if k not in a]
    reset = sum(list(a) != list(b) for a, b in pairs)
    schema = sum(a.keys() != b.keys() for a, b in pairs)
    reordered = [(a, b) for a, b in pairs
                 if [k for k in a if k in b] != [k for k in b if k in a]]
    pure = sum(a.keys() == b.keys() and all(scalar(a[k]) == scalar(b[k]) for k in a)
               for a, b in reordered)
    layout_bytes = sizes[0] if sizes else 0
    for idx, (a, b) in enumerate(pairs, 1):
        if list(a) != list(b):
            layout_bytes += sizes[idx]
        else:
            layout_bytes += sum(len(scalar(v)) for k, v in b.items()
                                if scalar(v) != scalar(a[k]))

    # Group equal displacements, including matches that moved as a block.
    runs = {"fixed": [], "shifted": []}
    aligned_bytes = 0
    for a, b in pairs:
        old = [encode({k: v})[1:-1] for k, v in a.items()]
        current = [encode({k: v})[1:-1] for k, v in b.items()]
        offsets = [old.index(piece) - i if piece in old else None
                   for i, piece in enumerate(current)]
        for delta, members in groupby(zip(offsets, current), key=lambda x: x[0]):
            if delta is not None:
                parts = [p for _, p in members]
                runs["shifted" if delta else "fixed"].append((len(parts), len(b",".join(parts))))
        aligned_bytes += sum(len(scalar(v)) for d, v in zip(offsets, b.values()) if d == 0)

    def escaped(text):
        return len(scalar(text)) > len(text.encode("utf-8")) + 2

    def identical_key(a, key):
        return any(k is key for k in a)

    cold = sizes[0] if sizes else 0
    changed_bytes = sum(len(scalar(new)) for _, new in changes)
    added_bytes = sum(len(scalar(v)) for v in added)
    fresh = len(first) + len(changes) + len(added)
    result = dict(
        frames=len(rows), transitions=len(pairs), fields=fields, references=2 * fields,
        empty_frames=widths.count(0), first_fields=len(first),
        min_fields=min(widths, default=0), max_fields=max(widths, default=0),
        string_values=len(strings), boolean_values=sum(type(v) is bool for v in values),
        integer_values=sum(type(v) is int for v in values), null_values=values.count(None),
        non_ascii_keys=sum(not k.isascii() for k in names),
        non_ascii_strings=sum(not s.isascii() for s in strings),
        escaped_keys=sum(map(escaped, names)), escaped_strings=sum(map(escaped, strings)),
        wire_bytes=wire, max_wire_bytes=max(map(len, documents), default=0),
        syntax_bytes=syntax, key_bytes=wire - syntax - sum(sizes), literal_bytes=sum(sizes),
        first_literal_bytes=cold, added_literal_bytes=added_bytes,
        changed_literal_bytes=changed_bytes, fresh_literal_bytes=cold + added_bytes + changed_bytes,
        layout_literal_bytes=layout_bytes, positional_literal_bytes=sum(sizes) - aligned_bytes,
        common_keys=len(common), added_keys=len(added),
        removed_keys=sum(len(a.keys() - b.keys()) for a, b in pairs),
        moved_keys=sum(list(a).index(k) != list(b).index(k) for a, b, k in common),
        same_key_refs=sum(identical_key(a, k) for a, _, k in common),
        same_value_refs=sum(a[k] is b[k] for a, b, k in common),
        same_pair_refs=sum(identical_key(a, k) and a[k] is b[k] for a, b, k in common),
        schema_resets=schema, order_resets=reset - schema, layout_resets=reset,
        pure_reorders=pure, survivor_reorders=len(reordered),
        changed_literals=len(changes), type_changes=sum(type(x) is not type(y) for x, y in changes),
        bool_int_changes=sum({type(x), type(y)} == {bool, int} for x, y in changes),
        equal_but_changed=sum(x == y for x, y in changes),
        fresh_fields=fresh, fresh_fields_ppm=fractions(fresh, fields),
        changed_common_ppm=fractions(len(changes), len(common)),
        adjacent_repeats=len(same_docs), adjacent_repeat_bytes=sum(map(len, same_docs)),
        repeated_documents=len(rows) - len(unique),
        repeated_document_bytes=wire - sum(map(len, unique)), history_complete=1,
    )
    for name, groups in runs.items():
        result[name + "_fields"] = sum(n for n, _ in groups)
        result[name + "_runs"] = len(groups)
        result[name + "_longest_run"] = max((n for n, _ in groups), default=0)
        result[name + "_run_bytes"] = sum(nbytes for _, nbytes in groups)
    later = fields - len(first)
    result["position_changed_ppm"] = fractions(later - result["fixed_fields"], later)
    return result


def verify(rows):
    before = list(map(encode, rows))
    expected = reference(rows)
    actual = describe(rows)
    assert type(actual) is dict and actual.keys() == expected.keys()
    assert all(type(k) is str and type(v) is int and v >= 0 for k, v in actual.items())
    assert actual == expected, {k: (actual[k], v) for k, v in expected.items() if actual[k] != v}
    assert list(map(encode, rows)) == before
    assert (actual["fresh_literal_bytes"] <= actual["positional_literal_bytes"]
            <= actual["layout_literal_bytes"] <= actual["literal_bytes"])
    assert actual["fresh_fields"] + actual["fixed_fields"] + actual["shifted_fields"] == actual["fields"]
    return actual


def controls():
    verify([])
    verify([{}, {}, {"": None}, {}, {"": None}])
    x, y = "雪\n", "雪\t"
    rows = [{"é": True, "k\n": x}, {"é": 1, "k\n": x}, {"é": 1, "k\n": x},
            {"k\n": x, "é": 1}, {"k\n": y, "é": False}, {"k\n": y, "é": 0}, {}, {}]
    a = verify(rows)
    assert (a["wire_bytes"], a["key_bytes"], a["literal_bytes"], a["syntax_bytes"]) == (143, 54, 55, 34)
    assert (a["changed_literals"], a["bool_int_changes"], a["equal_but_changed"]) == (4, 3, 2)
    assert (a["changed_literal_bytes"], a["fresh_literal_bytes"], a["layout_literal_bytes"]) == (14, 25, 33)
    assert (a["adjacent_repeats"], a["adjacent_repeat_bytes"]) == (2, 24)

    def mutate():
        current = {}
        for row in rows:
            current.clear()
            current.update(row)
            yield current
        current.clear()

    assert describe(mutate()) == a
    first = {"a": 1, "é": 2, "b": 3, "c": 4, "d": 5}
    second = {"a": 1, "é": 2, "c": 4, "d": 5, "b": 3}
    b = verify([first, second, {"x": 0, **second}])
    assert (b["fixed_runs"], b["fixed_run_bytes"]) == (1, 12)
    assert (b["shifted_runs"], b["shifted_longest_run"], b["shifted_run_bytes"]) == (3, 5, 46)
    assert (b["fresh_literal_bytes"], b["positional_literal_bytes"], b["layout_literal_bytes"]) == (6, 14, 16)

    name, value = "shared label Ψ", "separate string Ω"
    copies = {name.encode().decode(): value.encode().decode()}
    c = verify([{name: value}, copies, copies])
    assert c["adjacent_repeats"] == 2 and c["same_pair_refs"] == 1
    many = [{"n": i} for i in range(260)]
    many.extend([many[256], many[256], many[0], many[258]])
    d = verify(many)
    assert d["repeated_documents"] == 4 and d["adjacent_repeats"] == 1
    stream = describe(iter(many))
    assert stream["history_complete"] == 0 and stream["adjacent_repeats"] == 1


def collision():
    # One more possible document than there are buckets guarantees a pair.
    seen = {}
    for i in range(65537):
        row = {"index": i}
        slot = hash(encode(row)) & 0xffff
        if slot in seen:
            other = seen[slot]
            stats = verify([other, other, row, other, row])
            assert stats["repeated_documents"] == 3 and stats["adjacent_repeats"] == 1
            return
        seen[slot] = row
    raise AssertionError("no collision found")


def generated(seed):
    rng = Random(seed)
    chars = "".join(map(chr, range(32)))
    keys = ["", "é", "e\u0301", 'a"b', "x", "X", "\n", "\\", "⚓", chars, "🇳🇿"]
    choices = [True, False, 1, 0, None, -2**63, 2**63 - 1, chars, "", "雪", "😀\\\n", '"/']
    rows = [{k: choices[i] for i, k in enumerate(keys)}]
    for _ in range(50):
        if rng.randrange(4) == 0:
            row = dict(rng.choice(rows))
        else:
            row = {k: rng.choice(choices) for k in rng.sample(keys, rng.randrange(len(keys) + 1))}
        rows.append(row)
    return rows


def invalid():
    class Trap:
        armed = False

        def __hash__(self):
            if self.armed:
                raise AssertionError("unexpected hash")
            return 0

        def __eq__(self, other):
            raise AssertionError("unexpected equality")

        def __str__(self):
            raise AssertionError("unexpected conversion")

    class Text(str):
        pass

    key = Trap()
    bad = {key: 0}
    key.armed = True
    for expected, rows in [
        (TypeError, [bad, {"x": key}, {Text("a"): 0}, {"x": Text("a")}, {"": 1.2}, []]),
        (ValueError, [{"x": 2**63}, {"": -(2**63) - 1}, {"\ud800": 0}, {"x": "\udfff"}]),
    ]:
        for row in rows:
            try:
                describe([{}, row])
            except expected:
                continue
            raise AssertionError("bad record accepted")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    controls()
    collision()
    invalid()
    for seed in (1, 2):
        verify(generated(seed))
    print("Ordered JSON shape, byte costs, runs, identity and repeat checks passed.")
