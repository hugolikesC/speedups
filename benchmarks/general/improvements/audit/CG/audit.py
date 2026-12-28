"""Check ordered byte projections and audit the cost of unused catalog entries."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scalar(payload):
    """Dispatch each event independently to its requested output slots."""
    data, spec = payload
    if spec[0] == "alarms":
        return tuple(bytes(x - threshold for x in data if x >= threshold)
                     for threshold in spec[1])
    if spec[0] == "graphics":
        _, layers, materials, layer, tag, local, rgb = spec
        width = 1 + 3 * materials
        slots = [bytearray() for _ in range(layers * width)]
        for x in data:
            base = layer[x] * width
            slots[base].append(local[x])
            start = base + 1 + 3 * tag[x]
            for offset, channel in enumerate(rgb):
                slots[start + offset].append(channel[x])
    elif spec[0] == "print":
        _, lines, line, program, stations = spec
        width = 1 + len(stations)
        slots = [bytearray() for _ in range(lines * width)]
        for x in data:
            base = line[x] * width
            slots[base].append(program[x])
            for offset, table in enumerate(stations, 1):
                value = table[x]
                if value != 255:
                    slots[base + offset].append(value)
    else:
        raise ValueError(spec[0])
    return tuple(map(bytes, slots))


def observed_print(payload):
    """Demonstrate exact field sharing on the observed alphabet of one job."""
    data, (_, lines, line, program, stations) = payload
    present = bytes(sorted(set(data)))
    memo = {}
    outputs = []
    for group in range(lines):
        codes = bytes(x for x in present if line[x] == group)
        for index, table in enumerate((program, *stations)):
            keep = codes if index == 0 else bytes(x for x in codes if table[x] != 255)
            if not keep:
                outputs.append(b"")
                continue
            key = keep, keep.translate(table)
            if key not in memo:
                memo[key] = data.translate(table, present.translate(None, keep))
            outputs.append(memo[key])
    return tuple(outputs)


def require_equal(label, result, expected):
    if type(result) is not tuple or len(result) != len(expected):
        raise AssertionError((label, "outer type or length", type(result), len(expected)))
    for i, (got, want) in enumerate(zip(result, expected)):
        if type(got) is not bytes or got != want:
            raise AssertionError((label, "slot", i, type(got), got, want))


def check(label, payload, original, candidate):
    expected = scalar(payload)
    saved = []
    for method in (original, candidate):
        result = method(payload)
        require_equal((label, method.__name__), result, expected)
        saved.append(result)
    if payload[1][0] == "print":
        result = observed_print(payload)
        require_equal((label, "observed_print"), result, expected)
        saved.append(result)
    return expected, saved


def small_cases():
    # Enumerate equality patterns of three codes. 255 is a legal parent
    # name and color value. Only a station interprets it as a skip.
    patterns = (b"\0\0\0", b"\0\0\xff", b"\0\xff\0",
                b"\0\xff\xff", b"\0\xff\x11")
    tile = bytes((0, 1, 2, 1, 3, 4, 2, 255, 0))
    repeated = tile * 5
    disturbed = repeated[:-1] + b"\x02"
    line = bytes(3) + b"\x01" * 253
    for names, a, b in product(patterns, product((0, 254, 255), repeat=3),
                               product((0, 255), repeat=3)):
        first = bytes(a) + b"\xff" * 253
        second = bytes(b) + b"\0" * 253
        settings = ("print", 3, line, names + bytes(253), (first, second, first))
        yield ("print", names, a, b), (repeated, settings)

    # A fourth code forces a different material, so a selector can have
    # several overlapping column partitions and still require filtering.
    layer = bytes(4) + b"\x01" * 252
    material = bytes(3) + b"\x01" * 253
    for names, r, g, b in product(patterns, repeat=4):
        channels = tuple(x + b"\x64" * 253 for x in (r, g, b))
        settings = ("graphics", 3, 3, layer, material, names + b"\x21" * 253, channels)
        yield ("graphics", names, r, g, b), (disturbed, settings)

    for length in range(4):
        for levels in product((0, 1, 2, 254, 255, 256), repeat=length):
            yield ("alarms", levels), (repeated, ("alarms", levels))

    # Force a parent alias across materials, including every input byte.
    rgb = (bytes(range(256)), bytes(reversed(range(256))), b"\xff" * 256)
    specs = (
        ("graphics", 3, 3, layer, material, bytes(256), rgb),
        ("print", 3, line, b"\xff" * 256, ()),
        ("print", 3, line, bytes(256), rgb),
        ("alarms", (256, 7, 255, 7, 0, 2, 254, 1)),
    )
    inputs = (b"", b"\xff", repeated, disturbed, b"\xff" * 40, bytes(range(256)))
    for i, settings in enumerate(specs):
        for j, data in enumerate(inputs):
            yield ("limit", i, j), (data, settings)


def concentrated(enabled):
    """Ninety-six optional stations differ only outside the common batch."""
    data = b"\x07" + bytes((x * x + x // 7) % 7 for x in range(4096))
    program = bytes(reversed(range(256)))
    stations = tuple(bytes(255 if x == exception or (not enabled and x < 8)
                           else (x + 31) % 255 for x in range(256))
                     for exception in range(8, 104))
    return data, ("print", 1, bytes(256), program, stations)


def root_reads(method, payload, expected):
    """Count calls on the original source only. Return ordinary translated bytes."""
    data, spec = payload
    sizes = []

    class Counted(bytes):
        def translate(self, table, delete=b""):
            sizes.append(len(self))
            return super().translate(table, delete)

    result = method((Counted(data), spec))
    require_equal(("diagnostic", method.__name__), result, expected)
    return sum(sizes)


def test_support(original, candidate):
    retained = []
    for enabled in (False, True):
        data, spec = concentrated(enabled)
        extra = bytes(range(8, 104))
        name = "common command" if enabled else "inactive"
        earlier = []
        for suffix, block in (("base", data), ("extra", extra), ("combined", data + extra)):
            job = block, spec
            expected, saved = check((name, suffix), job, original, candidate)
            retained.append(((name, suffix), expected, saved))
            earlier.append(saved)
            if suffix == "extra":
                continue
            visits = tuple(root_reads(f, job, expected)
                           for f in (original, candidate, observed_print))
            offered = 97 if suffix == "combined" else (2 if enabled else 1)
            predicted = tuple(passes * len(block) for passes in (97, 97, offered))
            if visits != predicted:
                raise AssertionError((name, suffix, "root reads", visits, predicted))
            print(name, suffix, "length", len(block), "root bytes", visits,
                  "support discovery", len(block))
        for i, (a, b, both) in enumerate(zip(*earlier)):
            require_equal((name, "concatenation", i), both,
                          tuple(x + y for x, y in zip(a, b)))
    return retained


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Supply the reviewed trial.py and improved.py files in order.")
    original = load("original", sys.argv[1]).direct
    candidate = load("candidate", sys.argv[2]).improved
    retained = test_support(original, candidate)
    counts = {}
    for label, payload in small_cases():
        expected, saved = check(label, payload, original, candidate)
        counts[label[0]] = counts.get(label[0], 0) + 1
        if label[0] == "limit":
            retained.append((label, expected, saved))
    for label, expected, saved in retained:
        for i, result in enumerate(saved):
            require_equal((label, "retained", i), result, expected)
    print("PASS", counts, "support jobs", 6, "retained jobs", len(retained))


if __name__ == "__main__":
    main()
