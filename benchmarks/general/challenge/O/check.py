"""Compare every output byte with a scalar specification on public inputs."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError(path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def hours(a, b, c, room):
    result = 0
    for k in range(7):
        window = 3 << k
        if room & window == window:
            votes = sum(host & window == window for host in (a, b, c))
            if votes >= 2:
                result |= 1 << k
    return result


def oracle(block):
    name, settings, columns = block
    rows = zip(*columns, strict=True)
    if name == "meeting":
        return bytes(hours(*row) for row in rows)
    if name == "stencil":
        return bytes(bg if level < settings else fg for bg, fg, level in rows)
    if name == "rate":
        base, step, zone, fees = settings
        return bytes(base + w // step + (d // 32) * zone + fees[i] for w, d, i in rows)
    if name == "switches":
        return bytes(a ^ b for a, b in rows)
    raise ValueError(name)


def domains():
    ramp = bytes(range(256))
    inverse = ramp[::-1]
    scattered = bytes((173 * i + 13) % 256 for i in ramp)
    for cutoff in range(257):
        for alpha in (ramp, scattered):
            yield "stencil", cutoff, (ramp, inverse, alpha)

    # Background and foreground may differ only under one side of a busy mask.
    stripes = b"\0\xff" * 128
    window = b"\0" * 52 + b"\xff" * 128 + b"\0" * 76
    for alpha in (window, window[::-1], inverse, stripes, bytes(256), b"\xff" * 256):
        yield "stencil", 128, (ramp, inverse, alpha)
        yield "stencil", 128, (ramp, bytes(bytearray(ramp)), alpha)
    for front in (stripes, stripes[::-1]):
        yield "stencil", 128, (bytes(256), front, stripes)

    for step in (*range(1, 257), 1 << 200):
        yield "rate", (255 - 255 // step, step, 0, (0,)), (ramp, inverse, bytes(256))
    for zone in range(37):
        yield "rate", (255 - 7 * zone, 256, zone, (0,)), (scattered, ramp, bytes(256))
    for n in range(1, 257):
        ids = bytes(i % n for i in scattered)
        fees = tuple(reversed(range(n)))
        yield "rate", (256 - n, 257, 0, fees), (ramp, inverse, ids)
    for settings in (
        (6, 2, 8, (0, 66)), (1, 3, 4, (7, 7)),
        (0, 1 << 200, 36, (0, 3)), (0, 2, 0, (0, 128)),
    ):
        # Repeated maxima test the carry bound. Trailing zeros test exact width.
        yield "rate", settings, (stripes, stripes, b"\0\1" * 128)
        yield "rate", settings, (inverse, scattered, b"\1\0" * 128)

    # All 4**4 patterns of two bits per calendar at each possible start.
    for k in range(7):
        columns = tuple(bytes(((i >> shift) & 3) << k for i in ramp)
                        for shift in (0, 2, 4, 6))
        yield "meeting", None, columns
    across = b"\x80\x01" * 128
    full = b"\xff" * 256
    for inputs in ((across,) * 4, (full, ramp, inverse, across),
                   (b"\1" * 256, b"\3" * 256, b"\2" * 256, full),
                   (ramp, ramp, inverse, full), (ramp, inverse, ramp, full),
                   (ramp, inverse, inverse, full), (full, full, full, full),
                   (ramp, inverse, scattered, full), (ramp, inverse, scattered, bytes(256))):
        yield "meeting", None, inputs


def mixed():
    for n in (0, 1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65,
              127, 128, 129, 255, 256, 257, 1023, 1024, 1025, 4097):
        a = bytes((i * 17 + 19) % 256 for i in range(n))
        b = bytes((i * 59 + 23) % 256 for i in range(n))
        c = bytes((i * 37 + 53) % 256 for i in range(n))
        full = b"\xff" * n
        near = (a[:-1] + bytes((a[-1] ^ 128,))) if n else a
        yield "switches", None, (a, bytes(bytearray(a)))
        yield "meeting", None, (a, b, c, full)
        yield "rate", (6, 2, 8, (0, 66)), (a, b, bytes(i % 2 for i in c))
        yield "stencil", 172, (a, b, c)
        yield "switches", None, (a, near)
        yield "meeting", None, (c, b, a, near)
        yield "switches", None, (a, b)
        yield "rate", (0, 1, 0, (0,)), (near, b, bytes(n))
        yield "switches", None, (b, b)
        yield "switches", None, (bytes(n), full)
        yield "stencil", 172, (b, a, c)
        yield "switches", None, (full, bytes(n))


def packet_counts(label, packets):
    """Count the banks selected by the two packing rules, independent of cost."""
    banks = [cols for kind, _, cols in packets if kind == "switches"]
    wide = [len(a) for a, _ in banks if len(a) >= 32]
    changed = [len(a) for a, b in banks if a != b]
    same = [len(a) for a, b in banks if a == b]
    print(f"{label}, {len(banks)} banks, {len(same)} unchanged, "
          f"{len(set(same))} unchanged lengths. Packed banks and positions "
          f"optimized {len(wide)}/{sum(wide)}, competitor {len(changed)}/{sum(changed)}.")


def main(path):
    target = load("submitted", path)
    alternate = load("alternate", Path(__file__).with_name("competitor.py"))
    methods = (target.direct, target.strong, target.optimized, alternate.competitor)
    saved = []
    jobs = blocks = positions = 0

    def verify(case, payload):
        nonlocal jobs, blocks, positions
        expected = tuple(map(oracle, payload))
        for method in methods:
            actual = method(payload)
            if type(actual) is not tuple or len(actual) != len(expected):
                raise AssertionError((method.__name__, case, "outer type or size"))
            for i, (got, want) in enumerate(zip(actual, expected)):
                if type(got) is not bytes or got != want:
                    raise AssertionError((method.__name__, case, i, payload[i][:2]))
            saved.append((actual, expected))
        jobs += 1
        blocks += len(payload)
        positions += sum(map(len, expected))

    verify("empty", ())
    for seed in (1, 2):
        supplied = target.cases(seed)
        for key in ("first", "second", "third", "adverse"):
            verify((seed, key), supplied[key])
        packets = supplied["adverse"]
        packet_counts(f"Seed {seed} switches", packets)
        # Keep the same banks and dimensions but always change the final bit.
        late = tuple(("switches", None, (a, a[:-1] + bytes((a[-1] ^ 128,))))
                     for _, _, (a, _) in packets)
        verify((seed, "late changes"), late)
        packet_counts(f"Seed {seed} late changes", late)
        flat = sum(supplied.values(), ())
        verify((seed, "reordered"), flat[::-1] + flat + flat[:3])
    verify("domains", tuple(domains()))
    sequence = tuple(mixed())
    verify("mixed", sequence + sequence[::-1])
    if any(got != want for got, want in saved):
        raise AssertionError("a retained result changed")
    print(f"PASS {len(methods)} methods, each {jobs} calls, {blocks} blocks, "
          f"{positions} positions, exact types and retained replies.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py PATH_TO_TRIAL.py")
    main(Path(sys.argv[1]).resolve())
