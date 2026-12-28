"""Check full snapshots, exact dirty pages, aliases and counterexamples."""

from random import Random
from struct import unpack

from experiment import View, sample


def require(ok, context):
    if not ok:
        raise AssertionError(context)


def ink(raw):
    c, m, y = (255 - v for v in bytes.fromhex(raw.decode("ascii")))
    k = min(c, m, y) * 3 // 4
    tints = [v - k for v in (c, m, y)]
    tints = [v + v * (255 - v) // 1024 for v in tints]
    s = sum(tints)
    if s + k > 450:
        tints = [v * (450 - k) // s for v in tints]
    return tuple((v + 8) // 17 for v in tints + [k])


def box(raw):
    x, y, z, grams = unpack(">4H", raw)
    a, b, c = sorted((x + 2, y + 2, z + 2))
    span = c + 2 * (a + b)
    dim = -(-(a * b * c) // 5000)
    weight = -(-(grams + 120) // 1000)
    bill = max(dim, weight)
    size = 2 if span > 235 else int(span > 180 or c > 80)
    return min(255, bill), size, min(255, -(-bill // 20)), int(dim > weight)


def shift(raw):
    t, offset, length, pause = unpack(">HhHH", raw)
    start = (t + offset) // 15
    stop = -(-(t + offset + length) // 15)
    paid = max(0, stop - start - (min(length, pause) + 14) // 15)
    flags = int(start // 96 != (stop - 1) // 96) + 2 * max(0, paid - 32)
    return start % 96, stop % 96, paid, flags


def compare(inputs, target, modes):
    pages, sources, stages, frames = inputs
    current = list(sources)
    width = len(target(current[0]))
    views = [View(pages, sources, stages, width, name) for name in modes]
    history = []
    before = None
    stride = (len(pages) + 7) // 8
    membership = sum(len(set(page)) for page in pages)
    reads = len(sources)
    emitted = sum(map(len, pages)) * width
    stores = 0
    for frame in [None, *frames]:
        if frame:
            reads += len(frame)
            for key, raw in frame.items():
                current[key] = raw
        values = [target(raw) for raw in current]
        expected = tuple(tuple(bytes(values[k][i] for k in page) for page in pages)
                         for i in range(width))
        if before is not None:
            for a, b in zip(before, expected):
                for x, y in zip(a, b):
                    if x != y:
                        emitted += len(x)
                        stores += sum(u != v for u, v in zip(x, y))
        for view in views:
            published = view.work["pages"]
            old = view.value()
            result = old if frame is None else view.apply(dict(frame))
            require(type(result) is tuple and result == expected == view.value(), view.mode)
            require(all(type(col) is tuple and all(type(t) is bytes for t in col)
                        for col in result), view.mode)
            if view.mode == "indexed":
                w = view.work
                require(w["index_bytes"] == len(sources) * stride + membership, "mask writes")
                require(w["mask_copy"] == reads * stride, "mask decodes")
                require(w["translations"] == emitted, "translated payload")
            if view.mode == "posted":
                require(view.work["staging"] == stores + sum(map(len, pages)) * width,
                        "posted cell stores")
            if before is not None and view.mode in ("indexed", "posted"):
                different = 0
                for a, b in zip(old, result):
                    for x, y in zip(a, b):
                        different += x != y
                        require(x != y or x is y, "unchanged page was rebuilt")
                require(view.work["pages"] - published == different, view.mode)
            history.append((result, expected))
        before = expected
    for actual, expected in history:
        require(actual == expected, "snapshot mutated")
    return views


def stress(seed):
    rng = Random(seed)
    source = tuple(bytes([i, 255 - i, 7]) for i in range(256))
    pages = (b"\0", bytes(range(256)), bytes([0, 1, 255]) * 103, b"\xff\0\0")
    stages = (tuple, lambda a, b, c: (a, b, c & 7))
    edits = [{}, {1: b"\1\xfe\xff"}, {255: b"abc", 0: b"def"},
             {255: source[255], 0: source[0]}]
    for n in (1, 2, 40, 256, 2, 1):
        edits.append({k: bytes(rng.randrange(256) for _ in range(3))
                      for k in rng.sample(range(256), n)})
    modes = ("rows", "packed", "posted", "indexed", "auto")
    target = lambda raw: (raw[0], raw[1], raw[2] % 8)
    compare(((), source, stages, edits), target, modes)
    compare(((b"", b""), source, stages, edits), target, modes)
    compare((pages, source, stages, edits), target, modes)
    scattered = tuple(bytes([i % 4, i, 254, 255]) for i in range(67))
    compare((scattered, source, stages, edits), target, modes)
    sparse = ((b"\0\1", b"\xff"), source, stages, [{200: b"xyz"}, {}])
    views = compare(sparse, target, modes)
    require(views[-1].mode == "rows" and views[-2].work["decodes"] == 3, "unused IDs")
    for name, reference in (("ink", ink), ("box", box), ("shift", shift)):
        compare(sample(name, seed), reference, modes[1:])
    mixed = compare(sample("ink", seed, "mixed"), ink, modes[1:])
    skew = compare(sample("ink", seed, "outlier"), ink, modes[1:])
    require(mixed[-1].mode == "packed" and mixed[-1].work["pages"] ==
            mixed[-2].work["pages"], "mixed")
    require(skew[-1].work["pages"] > skew[-2].work["pages"], "misleading sample")
    p, s, steps, _ = sample("ink", seed, "outlier")
    header = p[:-1] + (b"\0" * 128,)
    require(View(header, s, steps, 4).mode == "indexed", "second sample")
    print(f"seed {seed} OK, applications, exact changed pages and fallback controls")


if __name__ == "__main__":
    stress(1)
    stress(2)
