"""Run against a reviewed and trusted trial.py supplied as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


local = load("projection_competitor", Path(__file__).with_name("competitor.py"))


def reference(payload):
    kind, spec, fields = payload
    if kind == "resize":
        w = len(fields[0]) if fields else 0
        order = tuple((w * i + w // 2) // spec for i in range(spec))
    elif kind == "finish":
        pairs = sorted((time, i) for i, time in enumerate(spec))
        order = tuple(i for _, i in pairs)
    elif kind == "calendar":
        day, flags = spec
        active = []
        for i, shut in enumerate(flags):
            if day % 7 < 5 and not shut:
                active.append(i)
            day += 1
        order = tuple(active)
    elif kind == "picklist":
        order = spec
    else:
        raise AssertionError(kind)
    output = tuple(bytes(field[i] for i in order) for field in fields)
    if kind == "finish":
        return order, tuple(time for time, _ in pairs), output
    if kind == "calendar":
        return order, output
    return output


def exact(value, expected):
    if type(value) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(value) == len(expected) and all(exact(x, y) for x, y in zip(value, expected))
    return type(expected) in (int, bytes) and value == expected


def check_one(target, payload):
    expected = reference(payload)
    for fn in (target.direct, target.strong, target.optimized, local.competitor):
        answer = fn(payload)
        if not exact(answer, expected):
            raise AssertionError((fn.__name__, payload[0], len(payload[2])))
    return answer, expected


def fields(width, count):
    # The upper address bits affect each byte, exposing misordered blocks.
    return tuple(bytes((i * 53 + (i >> 8) * 17 + j * 91) & 255 for i in range(width))
                 for j in range(count))


def boundaries():
    yield "resize", 17, ()
    yield "resize", 0, (b"", b"")
    for width, size in ((1, 80), (3, 2), (256, 257), (257, 256), (512, 17), (513, 380),
                        (514, 147), (768, 17), (1024, 63), (1024, 64), (1281, 1547)):
        yield "resize", size, fields(width, 6)
    for n in (0, 1, 3, 15, 16, 255, 256, 257, 515):
        f = fields(n, 9)
        yield "finish", tuple((n - i) % 7 for i in range(n)), f
        yield "finish", (4,) * n, f
        yield "picklist", (), f
        if n:
            yield "picklist", (n - 1,), f
            yield "picklist", (0, n - 1) * 11, f
        for day in range(7):
            yield "calendar", (day, bytes(255 if i % 13 == 0 else 0 for i in range(n))), f
    yield "calendar", (1, b"\1" * 513), fields(513, 4)
    yield "calendar", (6, bytes(256) + b"\1" * 256 + bytes(5)), fields(517, 4)
    yield "calendar", (2, bytes(32)), ()
    yield "finish", (2, 0, 0, 4), ()
    yield "picklist", (1, 0, 1), ()
    for count in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 16, 19):
        f = fields(513, count)
        for length in (128, 129, 850):
            yield "picklist", tuple((i * 73 + 201) % 513 for i in range(length)), f
    yield "picklist", (1, 500, 2, 0) * 42, (b"\xff" * 501,) * 8
    # One out-of-page request followed by a long run on one page.
    yield "picklist", (511,) + tuple(range(256)) * 4, fields(512, 8)
    # The middle looks regular, but the rest should exhaust the run budget.
    yield "picklist", (0, 256) * 40 + (2,) * 8 + (256, 0) * 40, fields(257, 5)
    # Exactly the final encodable 16-bit position.
    yield "picklist", (0,) + (65535, 65429, 65400) * 24, fields(65536, 4)


def centres():
    checked = 0
    edges = (127, 128, 129, 255, 256, 257, 511, 512, 513, 65535, 65536, 65537)
    for width in (*range(1, 65), *edges):
        for size in (*range(1, 65), *edges[:9], 1025, 2048, 2049):
            raw = local._centres(width, size)
            expected = bytes(((2 * i + 1) * width // (2 * size)) % 256 for i in range(size))
            if raw != expected:
                raise AssertionError((width, size))
            checked += 1
    return checked


def main(path):
    if (exact((True,), (1,)) or exact((bytearray(b"A"),), (b"A",))
            or exact((b"AB",), (b"BA",)) or exact([], ())):
        raise AssertionError("negative controls")
    target = load("reviewed_projection", path)
    outlier = (511,) + tuple(range(256)) * 4
    runs = local._runs(outlier)
    if not runs or [(start, len(keys)) for start, keys in runs] != [(256, 1), (0, 1024)]:
        raise AssertionError("outlier plan")
    saved = []
    for seed in (1, 2):
        cases = target.cases(seed)
        if tuple(cases) != ("first", "second", "third", "adverse"):
            raise AssertionError("job list")
        for payload in cases.values():
            answer, expected = check_one(target, payload)
            saved.append((answer, expected))
            rows = answer[-1] if payload[0] in ("finish", "calendar") else answer
            print(seed, payload[0], len(payload[2][0]), "->", len(rows[0]),
                  "positions,", len(rows), "fields,", sum(map(len, rows)), "output bytes")
    extra = 0
    for payload in boundaries():
        check_one(target, payload)
        extra += 1
    if not all(exact(a, b) for a, b in saved):
        raise AssertionError("prior answers changed")
    print(len(saved), "complete generated jobs,", extra, "boundary jobs and",
          centres(), "centre maps passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/trial.py")
    main(sys.argv[1])
