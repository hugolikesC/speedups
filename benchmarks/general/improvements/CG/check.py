"""Compare complete byte streams, then count projection input lengths separately."""

import importlib.util
from itertools import product
import sys

from improved import improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scalar(payload):
    data, spec = payload
    rows = []
    if spec[0] == "alarms":
        return tuple(bytes(x - t for x in data if x >= t) for t in spec[1])
    if spec[0] == "graphics":
        _, layers, materials, layer, tag, local, rgb = spec
        for l in range(layers):
            stream = [x for x in data if layer[x] == l]
            rows.append(bytes(local[x] for x in stream))
            for m in range(materials):
                for table in rgb:
                    rows.append(bytes(table[x] for x in stream if tag[x] == m))
    else:
        _, lines, line, program, stations = spec
        for l in range(lines):
            stream = [x for x in data if line[x] == l]
            rows.append(bytes(program[x] for x in stream))
            for table in stations:
                rows.append(bytes(table[x] for x in stream if table[x] != 255))
    return tuple(rows)


def logical_reads(method, payload, expected):
    # Separate diagnostic pass. Only descendants of the input carry the
    # counter. Table construction, probes and output copies are excluded.
    reads = 0

    class Traced(bytes):
        def translate(self, table, delete=b""):
            nonlocal reads
            reads += len(self)
            return Traced(bytes.translate(self, table, delete))

        def count(self, *args):
            nonlocal reads
            reads += len(self)
            return bytes.count(self, *args)

        def __getitem__(self, key):
            value = bytes.__getitem__(self, key)
            return Traced(value) if isinstance(key, slice) else value

    data, spec = payload
    result = method((Traced(data), spec))
    if tuple(map(bytes, result)) != expected:
        raise AssertionError("diagnostic changed contents")
    return reads


def exercise(name, payload, methods, report=False):
    expected = scalar(payload)
    counts = []
    errors = []
    for method in methods:
        try:
            actual = method(payload)
            if type(actual) is not tuple or any(type(row) is not bytes for row in actual):
                raise AssertionError("wrong result type")
            if actual != expected:
                i = next((i for i, pair in enumerate(zip(actual, expected))
                          if pair[0] != pair[1]), min(len(actual), len(expected)))
                raise AssertionError(f"first different row {i}")
            if report:
                counts.append(logical_reads(method, payload, expected))
        except Exception as error:
            errors.append((name, method.__name__, repr(error)))
    if report:
        print(name, "input", len(payload[0]), "output", sum(map(len, expected)),
              "projection reads", *counts)
    return errors


def edges():
    alphabet = bytes(range(256))
    levels = ("alarms", (256, 0, 255, 2, 0, 2, 251, 255, 1))
    yield "empty", (b"", levels)
    yield "no-limits", (alphabet, ("alarms", ()))
    yield "tile", (alphabet * 6, levels)
    yield "incomplete-tile", (alphabet * 6 + b"\x80", levels)
    yield "last-change", (alphabet * 5 + alphabet[:-1] + b"\x02", levels)
    yield "singletons", (b"\xff" * 113, ("alarms", (0, 254, 255, 256)))

    zero = bytes(256)
    skip = b"\xff" * 256
    rgb = (bytes((x >> 3) & 1 for x in alphabet),
           bytes((x >> 4) & 1 for x in alphabet), alphabet[::-1])
    layer = bytes(x // 32 for x in alphabet)
    material = bytes(x % 8 for x in alphabet)
    spec = ("graphics", 8, 8, layer, material, zero, rgb)
    yield "colliding-local", (alphabet * 4 + b"\x08", spec)
    xor = bytes(a ^ b for a, b in zip(*rgb[:2]))
    lossy = ("graphics", 8, 8, layer, material, zero, (*rgb[:2], xor))
    yield "lossy-channels", (alphabet * 4 + b"\x08", lossy)
    empty_groups = ("graphics", 5, 7, zero, zero, alphabet, rgb)
    yield "missing-groups", (alphabet, empty_groups)
    yield "empty-graphics", (b"", spec)

    enabled = bytes(x if x % 5 else 255 for x in alphabet)
    both = ("print", 9, layer, zero, (alphabet, skip, enabled, enabled, zero))
    yield "mixed-skip", (alphabet * 6, both)
    yield "empty-print", (b"", both)
    yield "program-only", (alphabet, ("print", 5, layer, alphabet[::-1], ()))
    lines = bytes(x // 4 for x in alphabet)
    program = bytes(x % 4 for x in alphabet)
    jobs = ("print", 64, lines, program, (enabled, alphabet[::-1]))
    yield "many-lines", (alphabet * 5 + b"\x07\xf3", jobs)
    yield "tiled-graphics", (alphabet * 5, spec)
    stations = tuple(bytes((x + j) % 255 if x < 8 or x == 8 + j else 255
                           for x in alphabet) for j in range(4))
    # Each sparse catalog branch actually accepts every observed code.
    skew = ("print", 1, zero, alphabet, stations)
    yield "skew", (bytes(range(8)) * 150 + b"\x06", skew)


def alias_cases():
    line = bytes(3) + b"\x01" * 253
    data = bytes((1, 0, 2, 1, 2, 0, 1))
    for names in product((0, 1), repeat=3):
        for codes in product((0, 1, 255), repeat=3):
            program = bytes(names) + bytes(253)
            commands = bytes(codes) + bytes(253)
            other = bytes(255 if x == 255 else 2 * x for x in commands)
            yield data, ("print", 2, line, program, (commands, other))


def main(trial_path, rival_path):
    original = load("original", trial_path)
    rival = load("rival", rival_path)
    methods = (original.direct, original.strong, original.optimized, original.nested_raw,
               rival.competitor, improved)
    print("projection order", *(m.__name__ for m in methods))
    errors = []
    total = 0
    for seed in (1, 2):
        for name, payload in original.cases(seed).items():
            errors.extend(exercise(f"{seed}-{name}", payload, methods, True))
            total += 1
    for name, payload in edges():
        errors.extend(exercise(name, payload, methods, True))
        total += 1
    for i, payload in enumerate(alias_cases()):
        errors.extend(exercise(f"alias-{i}", payload, methods))
        total += 1
    if errors:
        for error in errors:
            print("FAIL", *error)
        raise SystemExit(1)
    print("PASS", total, "jobs", total * len(methods), "full typed comparisons")


if __name__ == "__main__":
    _, trial_path, rival_path = sys.argv
    main(trial_path, rival_path)
