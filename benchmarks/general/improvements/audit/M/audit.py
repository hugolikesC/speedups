"""Audit two inspected modules. Supply trial.py followed by improved.py."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate, combinations_with_replacement
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("Expected a Python source module")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    kind = job[0]
    if kind == "cost":
        _, prices, power, starts = job
        return tuple(sum(prices[start + j] * p for j, p in enumerate(power))
                     for start in starts)
    if kind == "journey":
        _, left, right = job
        hist = Counter(a + b for a in left for b in right)
        return tuple(hist[i] for i in range(max(hist) + 1))
    _, width, image, w, patch = job
    rows = len(image) // width - len(patch) // w + 1
    offsets = [(j // w) * width + j % w for j in range(len(patch))]
    return tuple(sum((image[y * width + x + offset] - p) ** 2
                     for offset, p in zip(offsets, patch))
                 for y in range(rows) for x in range(width - w + 1))


def transpose(data, width):
    return bytes(data[row + x] for x in range(width)
                 for row in range(0, len(data), width))


def exchange_axes(job):
    _, width, image, w, patch = job
    return ("patch", len(image) // width, transpose(image, width),
            len(patch) // w, transpose(patch, w))


def _column(data, size):
    raw = bytearray(len(data) * size)
    raw[::size] = data
    return int.from_bytes(raw, "little")


def column_scores(job, usage=None):
    """Independent alternative for few valid horizontal or vertical positions."""
    _, width, image, w, patch = job
    height, h = len(image) // width, len(patch) // w
    rows, cols = height - h + 1, width - w + 1
    if cols > rows:
        scores = column_scores(exchange_axes(job), usage)
        return tuple(scores[x * rows + y] for y in range(rows) for x in range(cols))

    size = ((65025 * len(patch)).bit_length() + 7) // 8
    left = [_column(image[j::width], size) for j in range(width)]
    right = [_column(patch[j::w][::-1], size) for j in range(w)]
    norm = sum(p * p for p in patch)
    # A rolling horizontal sum per image row. Prefix these to get each
    # vertical window without any contributions crossing a row boundary.
    sums = [sum(v * v for v in image[i:i + w]) for i in range(0, len(image), width)]
    output = [0] * (rows * cols)
    drop = 8 * size * (h - 1)
    mask = (1 << (8 * size * rows)) - 1
    for x in range(cols):
        product = sum(left[x + j] * kernel for j, kernel in enumerate(right))
        if usage is not None:
            usage["products"] += w
            usage["field_pairs"] += height * h * w
            usage["extracted"] += rows
        raw = ((product >> drop) & mask).to_bytes(rows * size, "little")
        prefix = list(accumulate(sums, initial=0))
        for y in range(rows):
            dot = int.from_bytes(raw[y * size:(y + 1) * size], "little")
            output[y * cols + x] = norm + prefix[y + h] - prefix[y] - 2 * dot
        if x + 1 < cols:
            for i in range(height):
                off = i * width + x
                a, b = image[off], image[off + w]
                sums[i] += b * b - a * a
    return tuple(output)


def exhaustive_images():
    # Eleven independent choices. Each row is one of two black/white pairs.
    table = (b"\x00\xff", b"\xff\x00")
    for mask in range(1 << 11):
        data = b"".join(table[(mask >> i) & 1] for i in range(11))
        yield "paired rows", ("patch", 2, data[:14], 2, data[14:]), None


def patterned(width, height, salt):
    return bytes((salt + 43 * x + 19 * y + 7 * x * y + x * x) % 256
                 for y in range(height) for x in range(width))


def image_jobs():
    yield from exhaustive_images()
    for width in (8, 16, 32, 64, 256):
        yield "width family", ("patch", width, patterned(width, 32, 31),
                               width, patterned(width, 16, 149)), None
    for width, height, w, h in (
            (128, 32, 128, 16), (128, 32, 127, 16), (128, 32, 126, 16),
            (64, 40, 64, 38), (43, 12, 43, 6), (37, 13, 37, 7),
            (53, 15, 1, 9), (11, 13, 4, 7), (8, 10, 7, 1),
            (1, 1, 1, 1), (17, 9, 17, 9), (16, 4, 1, 1)):
        image, patch = patterned(width, height, 31), patterned(w, h, 149)
        job = "patch", width, image, w, patch
        expected = reference(job)
        rows, cols = height - h + 1, width - w + 1
        yield "wide" if (width, height, w, h) == (128, 32, 128, 16) else "shape", job, None
        transposed = tuple(expected[y * cols + x] for x in range(cols) for y in range(rows))
        yield "transpose", exchange_axes(job), transposed
        yield "rotation", ("patch", width, image[::-1], w, patch[::-1]), expected[::-1]
        yield "complement", ("patch", width, bytes(255 - i for i in image), w,
                             bytes(255 - i for i in patch)), expected
    for w, h in ((43, 6), (37, 7)):
        for flat in (True, False):
            # Areas 258 and 259 straddle the largest 24-bit squared score.
            patch = b"\xff" * (w * h - 1) + bytes([255 if flat else 254])
            for level in (0, 255):
                image = bytes([level]) * (w * 2 * h)
                error = sum((level - p) ** 2 for p in patch)
                yield "field boundary", ("patch", w, image, w, patch), (error,) * (h + 1)
    for center in (0, 1, 127, 128, 254, 255):
        yield "single pixel", ("patch", 16, bytes(range(256)), 1, bytes([center])), None


def cost_jobs():
    yield "no starts", ("cost", (1, 2), (2,), ()), None
    yield "empty cycle", ("cost", (10, 20), (), (2, 1, 0, 2)), (0,) * 4
    yield "one start", ("cost", (1, -1), (5, 7), (0,) * 4), (-2,) * 4
    dense = tuple(range(65))
    yield "ordered", ("cost", tuple(range(-96, 97)), tuple(range(-64, 65)), dense), None
    yield "constant prices", ("cost", (-11,) * 193, tuple(range(-64, 65)), dense), (0,) * 65
    for m, step, a, b in (
            (73, 1, 1, 1), (73, 1, 20, 15), (513, 1, 100, 10),
            (513, 1, 10000, 100), (513, 1, 10**6, 10**6),
            (1025, 3, 100, 10), (129, 2, 1 << 89, 7)):
        starts = tuple(range(2, 3 + 32 * step, step))
        starts = starts[::-1] + (starts[7], starts[0])
        prices = tuple(a if i % 5 in (0, 1) else -a for i in range(m + max(starts)))
        power = tuple(b if i % 11 == 0 else -b for i in range(m))
        job = "cost", prices, power, starts
        yield "signed", job, None
        yield "negate", ("cost", prices, tuple(-v for v in power), starts), tuple(
            -v for v in reference(job))
        if m == 1025:
            yield "origins", ("cost", tuple(v + 2**99 for v in prices),
                              tuple(v - 2**107 for v in power), starts), None
            yield "constant", ("cost", prices, (7,) * m, starts), None


def journey_jobs():
    samples = [s for k in range(1, 4)
               for s in combinations_with_replacement((0, 5, 17), k)]
    for a in samples:
        for b in samples:
            yield "duration pairs", ("journey", a, b), None
    for a, b in (((1, 1, 3, 4), (3, 8, 3)),
                 ((0, 400, 401), (2, 99, 100)),
                 ((0,) * 255 + (4,), (1,) * 256 + (6,))):
        original = reference(("journey", a, b))
        yield "multiplicity", ("journey", a, b), original
        # Switch the legs and apply the grid transformation t -> 3t + 8
        # to their sum, including all the required zero bins.
        stretched = ("journey", tuple(3 * t + 1 for t in b), tuple(3 * t + 7 for t in a))
        expected = [0] * (3 * (len(original) - 1) + 9)
        expected[8::3] = original
        yield "grid", stretched, tuple(expected)


def compare(label, name, job, expected, answer):
    if (type(answer) is not tuple or any(type(x) is not int for x in answer)
            or answer != expected):
        raise AssertionError((label, name, job, expected, answer))


def main(paths):
    if len(paths) != 2:
        raise SystemExit("usage: audit.py TRIAL.py IMPROVED.py")
    original = load("original", paths[0])
    target = load("candidate", paths[1])
    saved, by_kind, sizes, usage = [], Counter(), Counter(), Counter()
    for generator in (image_jobs, cost_jobs, journey_jobs):
        for label, job, relation in generator():
            expected = reference(job)
            if relation is not None:
                compare(label, "relation", job, expected, relation)
            by_kind[job[0]] += 1
            sizes[job[0]] += len(expected)
            methods = [original.direct, target.improved]
            if job[0] == "patch":
                methods.append(column_scores)
            for method in methods:
                try:
                    if label == "wide" and method is column_scores:
                        answer = method(job, usage)
                    else:
                        answer = method(job)
                except Exception as exc:
                    raise AssertionError((label, method.__name__, job)) from exc
                compare(label, method.__name__, job, expected, answer)
                saved.append((label, method.__name__, job, expected, answer))
    for record in saved:
        compare(*record)
    print("Job counts", dict(by_kind), "result lengths per main method", dict(sizes))
    print("Full replies checked and rechecked", len(saved))
    print("128 by 32 image with 128 by 16 patch, column method", dict(usage))


if __name__ == "__main__":
    main(sys.argv[1:])
