"""Usage: python3 -B check.py /path/to/trial.py"""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from random import Random

from competitor import competitor


def _literal(payload):
    raw, spec = payload
    if spec[0] == "alarms":
        return tuple(bytes(v - t for v in raw if v >= t) for t in spec[1])
    out = []
    if spec[0] == "graphics":
        _, layers, materials, layer, tag, local, channels = spec
        for k in range(layers):
            codes = [x for x in raw if layer[x] == k]
            out.append(bytes(local[x] for x in codes))
            for t in range(materials):
                group = [x for x in codes if tag[x] == t]
                for channel in channels:
                    out.append(bytes(channel[x] for x in group))
    else:
        _, lines, line, program, stations = spec
        for k in range(lines):
            codes = [x for x in raw if line[x] == k]
            out.append(bytes(program[x] for x in codes))
            for table in stations:
                out.append(bytes(table[x] for x in codes if table[x] != 255))
    return tuple(out)


def _more(seed):
    rng = Random(seed)
    alphabet = bytes(range(256))
    blank = bytes(256)
    full = b"\xff" * 256
    for n in (0, 1, 1024, 1025, 4096):
        data = bytes(rng.getrandbits(8) for _ in range(n))
        group = bytes(rng.randrange(3) for _ in alphabet)
        tag = bytes(rng.randrange(4) for _ in alphabet)
        values = bytes(rng.getrandbits(8) for _ in alphabet)
        partial = bytes(v if v & 1 else 255 for v in values)
        yield data, ("alarms", (256, 255, 0, 42, 42, 7, 31, 1, 255))
        yield data, ("graphics", 4, 5, group, tag, blank, (full, values, alphabet))
        yield data, ("print", 4, group, blank, (partial, full, blank, values, partial))
    data = alphabet * 6
    yield data, ("alarms", ())
    yield data, ("alarms", (256,))
    yield data, ("alarms", tuple(reversed(range(257))))
    yield data, ("graphics", 1, 1, blank, blank, full, (alphabet, blank, full))
    yield data, ("print", 1, blank, full, ())
    yield data, ("print", 1, blank, group, (blank, blank, full, alphabet))


def _require(result, expected):
    if (type(result) is not tuple or any(type(item) is not bytes for item in result)
            or result != expected):
        raise AssertionError("projection mismatch in type, length, order or byte values")


def check(path):
    spec = spec_from_file_location("submitted_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        if tuple(jobs) != ("first", "second", "third", "adverse"):
            raise AssertionError("unexpected workload keys")
        for payload in (*jobs.values(), *_more(seed)):
            expected = _literal(payload)
            for solve in (target.direct, target.strong, target.optimized, competitor):
                result = solve(payload)
                _require(result, expected)
            saved.append((result, expected))
    for result, expected in saved:
        _require(result, expected)
    print("ok", len(saved), "jobs,", sum(len(v) for v, _ in saved), "output streams per method")


if __name__ == "__main__":
    check(sys.argv[1])
