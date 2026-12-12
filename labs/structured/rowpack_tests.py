"""Run python3 -B rowpack_tests.py. No dependencies, external files or network."""
import json
from itertools import permutations
from random import Random

if __package__:
    from . import rowpack
else:
    import rowpack


def compact(x):
    return json.dumps(x, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def unpack_reference(wire):
    # Deliberately use expansions rather than the implementation's index loop.
    version, mode, keys, schema, dictionary, rows = wire
    require(version == "rp1", "unknown version")
    pooled, words = dictionary or ([], [])
    names = {keys[i] for i in pooled}
    result = []
    for row in rows:
        if mode == "s":
            order = [keys[i] for i in schema[row[0]]]
            values = row[1:]
        elif mode == "m":
            order = keys[:]
            for b, i in enumerate(schema):
                if (row[0] >> b) % 2:
                    order.remove(keys[i])
            values = row[1:]
        else:
            order, values = keys, row
        require(len(order) == len(values), "width disagreement")
        obj = dict(zip(order, values))
        for k, val in list(obj.items()):
            if mode == "o" and val == schema:
                del obj[k]
            elif k in names and type(val) is int:
                obj[k] = words[val]
        result.append(obj)
    return result


def roundtrip(source, mode=None):
    original = compact(source)
    wire = rowpack.encode(source)
    packed = compact(wire)
    require(compact(source) == original, "source mutated")
    require(compact(rowpack.encode(source)) == packed, "unstable encoding")
    wire = json.loads(packed)
    if mode is not None:
        require(wire[1] == mode, ("mode", wire[1], mode))
    require("\n" not in rowpack.guide(wire), "guide should be one line")
    require(compact(unpack_reference(wire)) == original, "reference mismatch")
    require(compact(rowpack.decode(wire)) == original, "ordered JSON mismatch")
    if wire[1] == "d":
        require(compact(rowpack._encode_general(source)) == packed, "direct encoder drift")
        require(compact(rowpack._decode(wire, direct=False)) == original, "direct decoder drift")
    require(compact(wire) == packed, "wire mutated")
    return wire


def layouts():
    roundtrip([], "d")
    roundtrip([{}, {}, {}], "d")
    mixed = [[0], [1], [], {}, {"key": ["", True, 3.0]}, None, False, True,
             0, -0.0, 1.25, 2**65, "line\nbreak", "a\"b", "ⓣ", "𝄞"]
    roundtrip([{"nested": x, "": mixed, "∑": None} for x in mixed], "d")
    roundtrip([{"x": 1}, {"y": None, "x": 0}, {"y": True}], "o")
    roundtrip([{"x": ""}, {"x": "~", "y": None}, {"x": "~1", "y": "~2"}])
    roundtrip([{"x": 1, "y": 2}, {"y": 2, "x": 1}, {}] * 5, "s")
    # More than 53 optional fields must never generate unsafe mask integers.
    w = roundtrip([{str(i): i} for i in range(60)], "s")
    require(not w[4], "numeric columns were pooled")
    keys = [str(i) for i in range(53)]
    largest = ["rp1", "m", keys, list(range(53)), [],
               [[2**53-1], [2**53-2, None], [2**52-1, 0]]]
    require(rowpack.decode(json.loads(compact(largest))) == [{}, {"0": None}, {"52": 0}],
            "mask boundary")
    values = [{"required": i, **{str(b): b for b in range(7) if i & 1 << b}}
              for i in range(128)]
    roundtrip(values, "m")
    text = "a repeated dictionary value with whitespace"
    w = roundtrip([{"k": text, "n": 0, "j": text},
                   {"k": None, "n": text, "j": text}] * 20, "d")
    require(w[4] == [[0, 2], [text]], "pool must not absorb mixed numeric fields")
    # Pool tie order, two-digit indices, nulls and multibyte text.
    roundtrip([{"a": "αβγ" + str(i % 20), "b": "αβγ" + str((i+7) % 20),
                "c": None, "d": "abc" if i else False} for i in range(210)], "d")
    # Nested payloads are ordinary JSON, never interpreted as references.
    source = [{"k": {"z": [[0, 1], "rp1", {"abc": 9}]}}]
    wire = roundtrip(source)
    out = rowpack.decode(wire)
    out[0]["k"]["z"][0].append(3)
    require(compact(source) == compact(rowpack.decode(wire)), "aliased output")
    source[0]["k"]["z"][0].append(4)
    require(compact(source) != compact(rowpack.decode(wire)), "aliased wire")


def byte_comparison():
    # Independently build all three varying-schema layouts for a common order.
    # The long string always benefits from pooling. The first row fixes order.
    names = ["category", "x", "y", "z", "q"]
    label = "reused Ω observation"
    cases = [[31, 29, 29, 31], [31] + list(range(16, 32)) * 3,
             [31, 16, 16, 17, 30] * 9]
    for masks in cases:
        table = [{k: label if k == "category" else i
                  for i, k in enumerate(names) if bits & (16 >> i)}
                 for bits in masks]
        variants = []
        for dictionary in ([], [[0], [label]]):
            sigs, indexed, filled, masked = [], [], [], []
            for row in table:
                sig = [names.index(k) for k in row]
                if sig not in sigs:
                    sigs.append(sig)
                cells = list(row.values())
                if dictionary:
                    cells[0] = 0
                indexed.append([sigs.index(sig)] + cells)
                filled.append([cells[sig.index(i)] if i in sig else "" for i in range(5)])
                missing = sum(1 << (i - 1) for i in range(1, 5) if i not in sig)
                masked.append([missing] + cells)
            optional = [i for i in range(5) if any(i not in s for s in sigs)]
            if optional != [1, 2, 3, 4]:
                for r in masked:
                    r[0] = sum(1 << j for j, col in enumerate(optional)
                               if r[0] & 1 << (col-1))
            for m, schema, rows in (("s", sigs, indexed), ("o", "", filled),
                                    ("m", optional, masked)):
                variants.append(len(compact(["rp1", m, names, schema, dictionary, rows])))
        require(len(compact(roundtrip(table))) == min(variants), "not minimum wire size")


def selection():
    # A frequent signature must not be trapped behind the first decimal
    # width boundary just because its first occurrence was late.
    shapes = list(permutations("abcd"))[:11]
    rows = [dict.fromkeys(keys, 0) for keys in shapes[:10] + [shapes[10]] * 50]
    w = roundtrip(rows, "s")
    names = [tuple(w[2][i] for i in sig) for sig in w[3]]
    require(names == [shapes[10]] + shapes[:10], "unstable signature ranking")
    require(len(compact(w)) == 867, "signature prefix cost")
    require(all(r[0] == 0 for r in w[5][10:]), "wrong signature remap")

    # Pooling a globally frequent one-character string across 13 optional
    # columns costs more index bytes than it saves. Keep the valuable column.
    sparse = [{"a": "abcde", **{str(j): "x" if i == 0 else None for j in range(13)}}
              for i in range(3)]
    w = roundtrip(sparse, "d")
    require(w[4] == [[0], ["abcde"]] and len(compact(w)) == 287, "pool subset")
    # Partial column coverage is also legal when a retained word itself
    # appears in an omitted column. There it must remain a literal string.
    repeated = [{"a": "x", **{str(j): "x" if i == 0 else None for j in range(13)}}
                for i in range(20)]
    w = roundtrip(repeated, "d")
    require(w[4] == [[0], ["x"]] and w[5][0][1:] == ["x"] * 13, "literal copy")
    # Exercise the same subset with mixed schemas and alternate key orders.
    roundtrip([sparse[0], {"a": "abcde"}, sparse[2], {"a": "abcde"}])
    reverse = [dict(reversed(list(sparse[0].items())))]
    roundtrip(sparse + reverse, "s")


def invalid():
    bad = [None, {}, "table", (), [False], [1], [None], [{"x": (1,)}],
           [{1: "x"}], [{"x": [{"k": {2: 1}}]}], [{"x": float("nan")}],
           [{"x": float("inf")}], [{"x": b"abc"}], [{"x": "\ud800"}]]
    loop = []
    loop.append(loop)
    bad.append([{"x": loop}])
    malformed = [None, {}, [], ["rp1"], ["rp0", "d", [], [], [], []],
                 ["rp1", "?", [], [], [], []], ["rp1", "d", ["x", "x"], [], [], []],
                 ["rp1", "d", [0], [], [], []], ["rp1", "d", [], [], [], [1]],
                 ["rp1", "d", [], [], [], [[1]]], ["rp1", "d", ["a"], [], [], [[]]],
                 ["rp1", "d", ["a"], [1], [], [[0]]],
                 ["rp1", "s", ["a"], [[0], [0]], [], [[0, 1]]],
                 ["rp1", "s", ["a"], [[0, 0]], [], [[0, 1, 1]]],
                 ["rp1", "s", ["a"], [[0]], [], [[]]],
                 ["rp1", "m", ["a"], [0], [], [[2]]],
                 ["rp1", "m", ["a"], [0], [], [[False, 1]]],
                 ["rp1", "o", ["a"], 1, [], [[1]]],
                 ["rp1", "o", ["a"], "", [[0], [""]], [[""]]],
                 ["rp1", "d", ["a"], [], [[0], ["a"]], [[False]]],
                 ["rp1", "d", ["a"], [], [[0], ["a"]], [[1.0]]],
                 ["rp1", "d", ["a"], [], [[0], ["a"]], [[-1]]],
                 ["rp1", "d", ["a"], [], [[0], ["a"]], [[1]]],
                 ["rp1", "s", ["a"], [[0]], [[0], ["a"]], [[0, 1]]],
                 ["rp1", "m", ["a"], [0], [], [[1, None]]],
                 ["rp1", "o", ["a"], "", [[0], ["a"]], [[False]]],
                 ["rp1", "d", ["a"], [], [], [[float("nan")]]]]
    for x in (-1, 1, True, 0.0, "0", None):
        malformed.extend([["rp1", "s", ["a"], [[x]], [], []],
                          ["rp1", "s", ["a"], [[0]], [], [[x, 0]]],
                          ["rp1", "d", ["a"], [], [[x], ["z"]], [[0]]]])
    for fn, inputs in ((rowpack.encode, bad), (rowpack.decode, malformed)):
        for x in inputs:
            try:
                fn(x)
            except ValueError:
                continue
            raise AssertionError(("accepted malformed input", x))
    print("Malformed inputs rejected", len(bad) + len(malformed))


def varied():
    rng = Random(512)
    pool = ["", "~", None, False, -0.0, True, 0, 1.0, 2**55, [], [0], {},
            {"": None, "x": ["α", "x"]}, "👩‍💻", "a frequent string"]
    for n in range(200):
        names = ["field" + str(i) for i in range(rng.randrange(1, 14))]
        result = []
        for _ in range(rng.randrange(1, 20)):
            if n % 3 == 0:
                rng.shuffle(names)
            row = {k: rng.choice(pool) for k in names if rng.random() > 0.4}
            if n % 4:
                row["label"] = "repeated status " + str(n % 7)
            result.append(row)
        roundtrip(result)
    print("Randomized ordered round-trips", 200)


def tables():
    dense = [{"reading_number": i, "measurement_unit": "kilopascals",
              "station": "central" if i % 2 else "south", "measurement": i / 10}
             for i in range(256)]
    optional = [{"row": i, **{"attribute_" + str(j): j
                               for j in range(7) if i & 1 << j}} for i in range(256)]
    mixed = [{"number": i, "value": "complete"} if i % 2 else
             {"value": "waiting", "number": i, "note": None} for i in range(256)]
    return (("dense", dense), ("optional", optional), ("mixed", mixed))


def examples():
    for label, rows in tables():
        wire = roundtrip(rows)
        size, packed = len(compact(rows)), len(compact(wire))
        print(label, wire[1], "compact UTF-8 bytes", size, "->", packed,
              "saved %.1f%%" % (100 * (size - packed) / size))


def benchmark():
    """Median process CPU per table, including validation and allocation."""
    from statistics import median
    from time import process_time_ns

    def paired(label, operation, general, fast, data):
        require(compact(general(data)) == compact(fast(data)), "benchmark output drift")
        durations = [[], []]
        for j in range(7):
            for i in ((0, 1) if j % 2 == 0 else (1, 0)):
                fn = (general, fast)[i]
                start = process_time_ns()
                for _ in range(5):
                    fn(data)
                durations[i].append((process_time_ns() - start) / 5000)
        a, b = map(median, durations)
        print("%-8s %-6s %7.1f -> %7.1f us  %.2fx" % (label, operation, a, b, a / b))

    dense = tables()[0][1]
    numeric = [{f"k{b}": i+b for b in range(8)} for i in range(256)]
    nested = [{"id": i, "r": [{"x": i, "v": [-2, "hello", None]}],
               "count": i**2} for i in range(256)]
    print("General vs direct path, 256 rows, median of 7 batches of 5, CPU microseconds/table")
    for label, data in (("dense", dense), ("numeric", numeric), ("nested", nested)):
        wire = rowpack.encode(data)
        paired(label, "encode", rowpack._encode_general, rowpack.encode, data)
        paired(label, "decode", lambda w: rowpack._decode(w, direct=False),
               rowpack.decode, wire)


def run_tests():
    layouts()
    byte_comparison()
    selection()
    invalid()
    varied()


if __name__ == "__main__":
    import sys
    run_tests()
    examples()
    if "--bench" in sys.argv:
        benchmark()
