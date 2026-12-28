"""Offline differential checks for the ordered projection trial."""

from itertools import product

import trial


def scalar(payload):
    data, (kind, *params) = payload
    if kind == "alarms":
        return tuple(bytes(x - t for x in data if x >= t) for t in params[0])
    if kind == "graphics":
        count, materials, layer, material, local, channels = params
        width = 1 + 3 * materials
        rows = [bytearray() for _ in range(count * width)]
        for x in data:
            base = width * layer[x]
            rows[base].append(local[x])
            for i, channel in enumerate(channels):
                rows[base + 1 + 3 * material[x] + i].append(channel[x])
    else:
        count, line, program, stations = params
        width = len(stations) + 1
        rows = [bytearray() for _ in range(count * width)]
        for x in data:
            base = width * line[x]
            rows[base].append(program[x])
            for i, station in enumerate(stations):
                if station[x] != 255:
                    rows[base + 1 + i].append(station[x])
    return tuple(map(bytes, rows))


def valid(obj, depth=0):
    assert depth <= 12
    if type(obj) is tuple:
        for item in obj:
            valid(item, depth + 1)
    elif type(obj) is str:
        assert obj.isascii()
    elif type(obj) is int:
        assert obj.bit_length() <= 256
    else:
        assert type(obj) in (bytes, bool, type(None))


def compare(payload):
    expected = scalar(payload)
    valid(payload)
    valid(expected)
    assert max(len(repr(payload)), len(repr(expected))) < 2 ** 20
    for method in (trial.direct, trial.strong, trial.nested_raw, trial.optimized):
        answer = method(payload)
        assert type(answer) is tuple and all(type(x) is bytes for x in answer)
        assert answer == expected
    return answer, expected


def streams(payload, expected):
    """Count stream bytes read by translations, excluding lookup metadata."""
    data, spec = payload
    groups, outputs = trial._groups(spec)
    unused = trial._CODES.translate(None, b"".join(groups))
    union = data.translate(None, unused) if unused and len(groups) > 1 else data

    def reads(n, keys, fields):
        if len(keys) == 256:
            return n * len(fields)
        extra = len(fields) * len(expected[fields[0][0]]) if len(fields) > 1 else 0
        return n + extra

    shared = len(data) if unused and len(groups) > 1 else 0
    shared += sum(reads(len(union), codes, f) for codes, f in groups.items() if codes)

    # Account for the extra control's intermediate raw streams independently.
    order = sorted(groups, key=len, reverse=True)
    scopes = {s: set(s) for s in groups}
    parent = {s: next((p for p in reversed(order) if scopes[s] < scopes[p]), None)
              for s in order}
    lengths = {s: len(expected[fields[0][0]]) for s, fields in groups.items()}
    lengths[None] = len(data)
    nested = 0
    for s, fields in groups.items():
        n = lengths[parent[s]]
        nested += (n + lengths[s] * len(fields) if s in parent.values()
                   else reads(n, s, fields))

    reused = 0

    def record(source, keys, fields, results):
        nonlocal reused
        reused += reads(len(source), keys, fields)
        trial._emit(source, keys, fields, results)

    assert len(data) > 1024 and len(groups) >= 3
    assert trial._reuse(data, groups, outputs, record) == expected
    return len(expected) * len(data), shared, nested, reused, sum(map(len, expected))


def collision_check():
    # Check all binary parent labels and ternary child decisions on four codes.
    for labels in product((0, 255), repeat=4):
        parent = bytes(labels)
        table = bytes.maketrans(bytes(range(4)), parent)
        for child in product((None, 0, 255), repeat=4):
            src = bytes(i for i, v in enumerate(child) if v is not None)
            dst = bytes(v for v in child if v is not None)
            possible = all(labels[i] != labels[j] or child[i] == child[j]
                           for i in range(4) for j in range(i))
            keys = trial._factor(src, [(0, dst)], table, parent)
            assert (keys is not None) == possible
            if possible:
                out = [None]
                trial._emit(parent, keys, [(0, dst)], out)
                assert out[0] == dst

    # A closer parent merges 0 and 1. A broader ancestor can separate them.
    data = bytes(range(5)) * 300
    groups = {bytes(range(4)): [(0, b"abcd")], bytes(range(3)): [(1, b"xxz")],
              bytes(1): [(2, b"!")]}
    visits = []

    def observe(source, *args):
        visits.append(len(source))
        trial._emit(source, *args)

    result = trial._reuse(data, groups, [b""] * 3, observe)
    assert result == (b"abcd" * 300, b"xxz" * 300, b"!" * 300)
    assert visits == [1500, 1200, 1200]


def main():
    collision_check()
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    print("seed case direct_reads strong_reads nested_raw_reads optimized_reads output_bytes")
    saved = []
    previous = {}
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        for name, payload in cases.items():
            assert payload != previous.get(name)
            answer, expected = compare(payload)
            saved.append((answer, expected))
            print(seed, name, *streams(payload, expected))
            for n in (0, 1, 1024, 1025):
                compare((bytes((255, 0)) * (n // 2) + bytes(n % 2), payload[1]))
        previous = cases
    for levels in ((), (0,), (256, 256), (127, 64, 255, 64, 10, 0)):
        compare((bytes(range(256)) * 5, ("alarms", levels)))
        compare((bytes(1400), ("alarms", levels)))
    z = bytes(256)
    compare((bytes(1300), ("graphics", 3, 2, z, z, z, (z, z, z))))
    compare((bytes(1300), ("print", 3, z, z, (z, b"\xff" * 256, z))))
    assert all(actual == expected for actual, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
