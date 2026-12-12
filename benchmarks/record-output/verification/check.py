"""Exact output, retained state and deterministic work counts for SnapshotEncoder."""
import gc
import json
from pathlib import Path
import sys
import tracemalloc
from unittest.mock import patch

PAIR = __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "--pair"
ROOT = Path(sys.argv[2]).resolve() if PAIR else Path(__file__).resolve().parents[3]
if PAIR and not (ROOT / "speedups" / "snapshots.py").is_file():
    raise SystemExit("expected a checkout containing speedups/snapshots.py")
sys.path.insert(0, str(ROOT))
from speedups import SnapshotEncoder
from speedups import snapshots


def compact(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def full(table, values):
    rows = [[name, values[table[name]]] for name in sorted(table)]
    return (compact(rows) + "\n").encode("ascii")


def shared_patch(singleton):
    """Same 96 edits and two new versions, permuted over 144 existing names."""
    table = {f"row/{i:03d}": i for i in range(144)}
    values = {i: [i] for i in range(144)}
    encoder = SnapshotEncoder()
    if encoder.encode(table, values) != full(table, values):
        raise AssertionError("cold output")
    values[144] = ["A"]
    values[145] = ["B" * 4096]
    for i in range(96):
        table[f"row/{i:03d}"] = 144 if i == singleton else 145
    calls = [0, 0]
    original = snapshots._value

    def counted(value):
        if value is values[144]:
            calls[0] += 1
        elif value is values[145]:
            calls[1] += 1
        return original(value)

    with patch.object(snapshots, "_value", counted):
        answer = encoder.encode(table, values)
    if answer != full(table, values):
        raise AssertionError("updated output")
    return tuple(calls)


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def state(encoder, table, values, expected):
    """Audit the package's five retained fields, including optional row fragments."""
    names = sorted(table)
    ids = tuple(table[p] for p in names)
    require(encoder._names == names and encoder._ids == ids, "stale names or versions")
    require(encoder._output == expected and type(encoder._output) is bytes, "saved reply")
    pick = encoder._pick
    if not names:
        require(pick is None and encoder._parts is None, "nonempty state after reset")
        return
    # Distinct ranks detect wrong positions even where real IDs are aliases.
    require(pick(dict(zip(names, range(len(names))))) == tuple(range(len(names))), "lookup order")
    parts = encoder._parts
    if parts is None:
        return  # Direct output can drop the fragment table entirely.
    require(len(parts) == 2 * len(names) + 1 and parts[-1] == "]]\n", "fragment count")
    for i, (name, version) in enumerate(zip(names, ids)):
        opening = ("[[" if i == 0 else "],[") + compact(name) + ","
        require(parts[2 * i] == opening, "stale name fragment")
        require(parts[2 * i + 1] == compact(values[version]), "stale answer fragment")


def visit(encoder, table, values):
    expected = full(table, values)
    actual = encoder.encode(table, values)
    require(type(actual) is bytes and actual == expected, "incorrect bytes")
    state(encoder, table, values, expected)
    return actual


def contraction():
    encoder = SnapshotEncoder()
    large = {f"data/{i:04}": i for i in range(512)}
    values = {i: [i, "z" * 4096] for i in range(512)}
    values[0] = None
    values[512] = False
    # Allocate the caller's inputs and full answers before tracing.
    plans = [(large, values), ({"one": 0}, values), (large, values),
             ({"another": 512}, values), ({}, {})]
    plans = [(t, v, full(t, v)) for t, v in plans]
    for t, v, expected in plans:
        require(encoder.encode(t, v) == expected, "contraction")
        state(encoder, t, v, expected)
    # Repeat with no retained replies or reference work inside the observation.
    if tracemalloc.is_tracing():
        return
    gc.collect()
    tracemalloc.start()
    samples = []
    try:
        for t, v, expected in plans:
            require(encoder.encode(t, v) == expected, "trace output")
            gc.collect()
            samples.append(tracemalloc.get_traced_memory()[0])
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    print("Traced live bytes for 512, 1, 512, 1, 0 rows", samples, "peak", peak)


def sliding():
    def name(i):
        return ("\ud800" if i % 2 else "\0") + f"/{i:06}"

    encoder = SnapshotEncoder()
    table = {name(i): i for i in range(9)}
    values = {i: {"n": i, "data": [None]} for i in range(9)}
    retained = []
    calls = 0
    original = snapshots._value

    def counted(value):
        nonlocal calls
        calls += 1
        return original(value)

    with patch.object(snapshots, "_value", counted):
        visit(encoder, table, values)
        for i in range(3000):
            last = i + 9
            row = values.pop(table.pop(name(i)))
            row["data"][0] = bool(i % 3)
            row["n"] = last
            values[last] = row
            table[name(last)] = last
            got = visit(encoder, table, values)
            if i % 503 == 0:
                retained.append((got, full(table, values)))
    require(calls == 3009, "expected one fresh value per window shift")
    encoder.clear()
    state(encoder, {}, {}, b"[]\n")
    require(all(got == expected for got, expected in retained), "changed earlier reply")


def aliases():
    def unexpected(value):
        raise AssertionError("moving an alias encoded an unchanged payload")

    encoder = SnapshotEncoder()
    base = sys.hash_info.modulus
    versions = [base * (2**521 + i) + 19 for i in range(16)]
    require(len(set(map(hash, versions))) == 1, "expected colliding IDs")
    values = {v: [i, None] for i, v in enumerate(versions)}
    values.update(zip(versions, (None, False, 0, "", [])))
    table = {f"base{i}": v for i, v in enumerate(versions)}
    payload = {"left": True, "right": [0]}
    table.update({"main": 0, "copy": 0, "move0": 0})
    values[0] = payload
    visit(encoder, table, values)
    for i in range(1, 301):
        moved = f"move{i}"
        table[moved] = table.pop(f"move{i - 1}")
        with patch.object(snapshots, "_value", unexpected):
            visit(encoder, table, values)
        del values[i - 1]
        if i % 3 == 1:
            payload["left"] = 1 if type(payload["left"]) is bool else True
        elif i % 3 == 2:
            first = next(iter(payload))
            payload[first] = payload.pop(first)
        else:
            payload["right"][0] = i
        values[i] = payload
        table.update({"main": i, "copy": i, moved: i})
        # Rotate colliding versions among unchanged names.
        for j in range(5):
            table[f"base{j}"] = versions[(i + j) % 5]
        visit(encoder, table, values)


def failures():
    initial = {f"key/{i:02}": i for i in range(13)}
    for error in (KeyError, TypeError):
        for mode in ("cold", "patch", "move", "replace"):
            for position, name in enumerate(initial):
                enc = SnapshotEncoder()
                values = {i: ["original", i] for i in range(13)}
                if mode != "cold":
                    visit(enc, initial, values)
                trial = initial.copy()
                if mode == "move":
                    del trial[name]
                    trial[name + "!"] = 100 + position
                else:
                    for j, key in enumerate(initial):
                        if mode != "patch" or (j - position) % 13 < 8:
                            trial[key] = 100 + j
                values.update({100 + j: ["pending", j] for j in range(13)})
                if error is KeyError:
                    del values[100 + position]
                else:
                    values[100 + position] = [object()]
                try:
                    enc.encode(trial, values)
                except error:
                    pass
                else:
                    raise AssertionError((mode, position, error))
                state(enc, {}, {}, b"[]\n")
                fresh = {i: ["recovered", i] for i in (*initial.values(), *trial.values())}
                visit(enc, initial, fresh)
                visit(enc, trial, fresh)


def main():
    require(set(SnapshotEncoder.__slots__) == {"_names", "_pick", "_ids", "_parts", "_output"},
            "review state coverage after a layout change")
    pair = shared_patch(0), shared_patch(1)
    print("Calls for (A, B) with A first, second", pair)
    require(pair == ((1, 1), (1, 1)), "shared patch repeated an encoding")
    for i in range(2, 96):
        require(shared_patch(i) == (1, 1), f"shared patch at {i}")
    contraction()
    sliding()
    aliases()
    failures()
    print("Passed 96 alias placements, contraction, 3,000 shifts, 300 alias cycles and 104 failures.")


if __name__ == "__main__":
    if PAIR:
        print(shared_patch(0), shared_patch(1))
    else:
        main()
