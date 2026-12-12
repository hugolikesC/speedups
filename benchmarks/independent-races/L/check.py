"""Check compressed-mask procedures against independent bitmap intersections."""

import argparse
from functools import partial
from random import Random
from statistics import median
from time import process_time_ns
from types import GeneratorType

if __package__:
    from .fixtures import _area, _inputs, _leap, _merge, cases
else:
    from fixtures import _area, _inputs, _leap, _merge, cases


def require(ok, label):
    if not ok:
        raise AssertionError(label)


def raster(runs):
    """Expand foreground spans into one byte per pixel for a test oracle."""
    require(len(runs) % 2 == 0, "unpaired endpoint")
    pixels = bytearray(runs[-1] if runs else 0)
    previous = 0
    for left, right in zip(runs[::2], runs[1::2]):
        require(previous <= left < right, "invalid runs")
        pixels[left:right] = b"\1" * (right-left)
        previous = right
    return int.from_bytes(pixels, "little")


def sweep(a, b):
    """Ordinary streaming control using a pair iterator for each layer."""
    ia, ib = iter(a), iter(b)
    pairs = zip(ib, ib)
    count = 0
    try:
        z, v = next(pairs)
        for x, u in zip(ia, ia):
            while v < u:
                if v > x:
                    count += v - (x if x > z else z)
                z, v = next(pairs)
            if u > z:
                count += u - (x if x > z else z)
    except StopIteration:
        pass
    return count


def consume(factory, verify=False):
    it = factory()
    while True:
        try:
            step = next(it)
        except StopIteration as done:
            return done.value
        if verify:
            require(step is None, "yield must be None")


def compare(a, b, expected):
    for answer in (_area(a, b), sweep(a, b), consume(partial(_merge, a, b), True),
                   consume(partial(_leap, a, b), True)):
        require(type(answer) is int and answer == expected, "intersection area")


def edge_cases():
    # A transition into or out of foreground corresponds to one endpoint.
    masks = [tuple(i for i in range(7) if (bits ^ (bits << 1)) & (1 << i))
             for bits in range(64)]
    for x, a in enumerate(masks):
        for y, b in enumerate(masks):
            compare(a, b, (x & y).bit_count())

    # Cut through a run in one layer, then through runs in both layers.
    pairs = [(tuple(range(0, 4096, 2)), tuple(range(1024, 3072)))]
    for n in (3, 4, 5, 127, 128, 129, 255, 256, 257, 511, 512, 513):
        a = tuple(t for i in range(n) for t in (3*i, 3*i+2))
        pairs.extend(((a, (1, 3*n)), (a, (3*n-1, 3*n+1)), (a, (3*n-2, 3*n+1)),
                      (a, (0, 1, 1, 3*n-1)), (a, a)))
    for a, b in pairs:
        expected = (raster(a) & raster(b)).bit_count()
        compare(a, b, expected)
        compare(b, a, expected)
    print("Passed 4,096 small pairs and", 2*len(pairs), "boundary checks")


def benchmark(name, direct, factories, a, b):
    methods = {"direct": direct, "sweep": partial(sweep, a, b)}
    methods.update((label, partial(consume, f)) for label, f in factories.items())
    samples = {label: [] for label in methods}
    order = list(methods)
    rng = Random(5127)
    expected = direct()
    for fn in methods.values():
        require(fn() == expected, "warmup")
    for _ in range(7):
        rng.shuffle(order)
        for label in order:
            fn = methods[label]
            start = process_time_ns()
            result = fn()
            elapsed = process_time_ns() - start
            require(result == expected, "timed run")
            samples[label].append(elapsed / 1000)
    print(f"{name:12}", *(f"{label} {median(ts):7.1f}" for label, ts in samples.items()))


def verify(seed, timed):
    requests = list(cases(seed))
    require([r[0] for r in requests] == ["l-strokes", "l-clusters", "l-columns"], "names")
    population = None
    for (name, direct, factories), (tag, a, b) in zip(requests, _inputs(seed), strict=True):
        require(name == tag and len(a) == len(b) == 2*160*96, "input shape")
        for runs in (a, b):
            require(all(x // 2048 == (y-1) // 2048 == k // 96 and 4 <= y-x <= 7
                        for k, (x, y) in enumerate(zip(runs[::2], runs[1::2]))), "raster rows")
        require(type(factories) is dict and list(factories) == ["merge", "leap"], "factories")
        pixels_a, pixels_b = raster(a), raster(b)
        sizes = pixels_a.bit_count(), pixels_b.bit_count()
        require(population is None or population == sizes, "foreground totals changed")
        population = sizes
        answer = (pixels_a & pixels_b).bit_count()
        require(type(direct()) is int and direct() == sweep(a, b) == answer, "direct")
        for make in factories.values():
            first, second = make(), make()
            require(type(first) is type(second) is GeneratorType and first is not second, "fresh")
            require(next(first) is None and next(second) is None, "initial step")
            first.close()
            require(consume(lambda: second, True) == answer, "independent state")
            result = consume(make, True)
            require(type(result) is int and result == answer, "fresh answer")
        if timed:
            benchmark(name, direct, factories, a, b)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="check one seed only")
    parser.add_argument("--bench", action="store_true", help="time isolated procedures")
    args = parser.parse_args()
    if not args.quick:
        edge_cases()
    if args.bench:
        print("Median process CPU microseconds per fresh request in seven shuffled rounds")
    verify(78141, args.bench)
    if not args.quick:
        verify(0, False)
        verify(-493192, False)
    print("All generated mask checks passed")


if __name__ == "__main__":
    main()
