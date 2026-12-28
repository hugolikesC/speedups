"""Differential checks and a bounded experiment on periodic record orders."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    """Build the specification one byte at a time, without record slices."""
    kind, width, *args = job
    if kind == "streams":
        stations, data = args
        output = [bytearray() for _ in range(stations)]
        for i, value in enumerate(data):
            output[(i // width) % stations].append(value)
        return tuple(map(bytes, output))
    if kind == "glyphs":
        height, columns, indices, data = args
        answer = []
        for number in indices:
            band, col = divmod(number, columns)
            pixels = bytearray()
            for row in range(band * height, (band + 1) * height):
                pos = (row * columns + col) * width
                for j in range(width):
                    pixels.append(data[pos + j])
            answer.append(bytes(pixels))
        return tuple(answer)
    if kind == "rings":
        pivot, banks = args
        answer = []
        for bank in banks:
            size = len(bank) // width
            answer.append(bytes(bank[((pivot - t) % size) * width + j]
                                for t in range(1, size + 1) for j in range(width)))
        return tuple(answer)
    if kind == "mesh":
        pitch, indices, frames = args
        return tuple(bytes(data[i * pitch + j] for i in indices for j in range(width))
                     for data in frames)
    raise AssertionError(kind)


def periodic_plan(width, pitch, indices):
    """Witness for interleaved arithmetic progressions. Decline on any mismatch."""
    n = len(indices)
    for period in (1, 2, 3):
        if n < 2 * period:
            break
        axes = []
        for phase in range(period):
            first = indices[phase]
            step = indices[phase + period] - first
            count = 1 + (n - 1 - phase) // period
            if any(indices[phase + t * period] != first + t * step
                   for t in range(2, count)):
                break
            axes.append((first * pitch, step * pitch, count))
        if len(axes) == period:
            return width, n, tuple(axes)
    return None


def lanes(plan, source):
    """Fill one output byte lane per phase and within-record byte."""
    width, n, axes = plan
    out = bytearray(n * width)
    for phase, (start, stride, count) in enumerate(axes):
        for j in range(width):
            a = start + j
            if stride:
                b = a + stride * count
                values = source[a:b if b >= 0 else None:stride]
            else:
                values = source[a:a + 1] * count
            out[phase * width + j::len(axes) * width] = values
    return bytes(out)


def pattern(size, salt=0):
    return bytes((73 * i + 17 * (i // 256) + salt) % 256 for i in range(size))


def mesh(width, pitch, indices):
    # The first source ends at the rightmost requested field. A second
    # carries some extra bytes. The last reference repeats the first.
    n = max(indices, default=0) * pitch + width
    first = pattern(n)
    second = pattern(n + width - 1, 133)
    return "mesh", width, pitch, indices, (first, second, first)


def small_jobs():
    for width in (1, 2, 5):
        for stations, ticks in product((1, 2, 4), (0, 1, 3)):
            yield "interleave", ("streams", width, stations, pattern(width * stations * ticks))
        for height, cols in product((1, 2, 7), (1, 3)):
            last = 3 * cols - 1
            data = pattern(width * height * (last + 1))
            for indices in ((), (last, 0, last, cols, 1)):
                yield "atlas", ("glyphs", width, height, cols, indices, data)
        for size in range(1, 8):
            a = pattern(size * width)
            banks = (a, pattern(len(a), 9), a)
            for pivot in range(size):
                yield "wrap", ("rings", width, pivot, banks)
    yield "no banks", ("rings", 4, 0, ())
    yield "no frames", ("mesh", 3, 4, (2, 1), ())
    for width, pitch in ((1, 1), (2, 2), (3, 4), (4, 2), (5, 3), (12, 16)):
        for length in range(5):
            for ids in product(range(3), repeat=length):
                yield "small order", mesh(width, pitch, ids)


def long_jobs():
    for n in (15, 16, 17, 255, 256, 257, 513, 544):
        # Unaligned starting byte, but the 12-byte stride fits four-byte rows.
        ids = tuple(1 + 4 * i for i in range(n))
        yield "offset", mesh(4, 3, ids)
        yield "reverse offset", mesh(4, 3, ids[::-1])
        # Change the interior while preserving the coarse progression endpoints.
        altered = list(range(n))
        for j in (7, 15, 255, 511):
            if j + 1 < n - 1:
                altered[j], altered[j + 1] = altered[j + 1], altered[j]
        yield "swaps", mesh(3, 6, tuple(altered))
        yield "reverse swaps", mesh(3, 6, tuple(reversed(altered)))
        if n > 256:
            # An extrapolated final record would lie outside the first source.
            altered[-1] = 0
            yield "short source", mesh(3, 6, tuple(altered))
    runs = tuple(range(128)) + (6,) * 33 + tuple(range(180, 0, -3))
    yield "forward repeat backward", mesh(5, 5, runs)
    yield "constant phase", mesh(3, 4, tuple(i // 2 if i % 2 else 7 for i in range(129)))
    winding = tuple(3 * i + j for i in range(256) for j in (0, 2, 1))
    yield "triangle order", mesh(12, 12, winding)
    yield "partial triangle", mesh(3, 4, winding[:-1])
    yield "reversed triangles", mesh(3, 4, winding[::-1])
    yield "unprofitable wide lanes", mesh(513, 514, (1, 3, 5))
    yield "padded forward", mesh(12, 16, tuple(range(1, 1024, 2)))
    yield "padded reverse", mesh(12, 16, tuple(range(1023, 0, -2)))
    yield "past dense cutoff", mesh(12, 16, tuple(range(2, 1025, 2)))
    changed = list(range(1, 1024, 2))
    changed[-3], changed[-2] = changed[-2], changed[-3]
    yield "late irregularity", mesh(12, 16, tuple(changed))


def verify(expected, actual, label):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((label, "outer type or length"))
    for index, (wanted, got) in enumerate(zip(expected, actual)):
        if type(got) is not bytes:
            raise AssertionError((label, index, "not plain bytes"))
        if got != wanted:
            first = next((j for j, pair in enumerate(zip(wanted, got))
                          if pair[0] != pair[1]), min(len(got), len(wanted)))
            raise AssertionError((label, index, "first differing byte", first,
                                  wanted[first:first + 12], got[first:first + 12]))


def main(trial_path, improved_path):
    direct = load("original_projection", trial_path).direct
    improved = load("candidate_projection", improved_path).improved
    saved = []
    counts = dict(streams=0, glyphs=0, rings=0, mesh=0)
    witnesses = 0
    for jobs in (small_jobs(), long_jobs()):
        for name, job in jobs:
            kind = job[0]
            counts[kind] += 1
            label = kind, name, counts[kind]
            expected = reference(job)
            for tag, fn in (("direct", direct), ("improved", improved)):
                reply = fn(job)
                verify(expected, reply, (label, tag))
                saved.append((expected, reply, (label, tag)))
            if kind == "mesh":
                _, width, pitch, ids, frames = job
                plan = periodic_plan(width, pitch, ids)
                if name == "late irregularity" and plan is not None:
                    raise AssertionError("invalid regular order accepted")
                if plan is not None:
                    witness = tuple(lanes(plan, frame) for frame in frames)
                    verify(expected, witness, (label, "lanes"))
                    witnesses += 1
                if name in ("padded forward", "padded reverse", "triangle order",
                            "unprofitable wide lanes"):
                    if plan is None:
                        raise AssertionError((name, "missing period"))
                    print(name, "requested fields", len(ids), "predicted dense fields", max(ids) + 1,
                          "lane assignments", width * len(plan[2]), "per distinct frame")
    for expected, reply, label in saved:
        verify(expected, reply, label)
    print("PASS", counts, "retained tuples", len(saved), "periodic checks", witnesses)


if __name__ == "__main__":
    main(*argv[1:])
