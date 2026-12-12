"""Check the generated binary batches independently of any batch optimizer."""
import argparse
from hashlib import shake_256
from io import BytesIO
from statistics import median
from sys import getsizeof
from time import perf_counter_ns
import wave

if __package__:
    from .cases import cases
else:
    from cases import cases


def require(condition, label):
    if not condition:
        raise AssertionError(label)


def wave_info(data):
    with wave.open(BytesIO(data), "rb") as src:
        count = src.getnframes()
        require(src.readframes(count + 1) == data[44:], "PCM payload")
        return src.getframerate(), src.getnchannels(), src.getsampwidth() * 8, count


def strip_pixels(record):
    # Recreate the original raster directly without parsing a PackBits command.
    edition, number = record[2]
    samples = shake_256(edition + bytes([number])).digest(16 * 18)
    canvas = bytearray(16 * 64)
    for y in range(16):
        row = samples[18*y:18*(y+1)]
        start = 64*y + 4 + row[0] % 32
        width = 2 + row[1] % 15
        canvas[start:start+width] = row[2:2+width]
    return bytes(canvas)


def page_data(stream):
    # Each 512-byte unit has 254 stored bytes and 258 bytes of zero fill.
    size = int.from_bytes(stream[3:5], "little")
    require(size % 254 == 0 and size ^ int.from_bytes(stream[5:7], "little") == 65535,
            "stored block length")
    return stream[7:7+size].ljust(512 * (size // 254), b"\0")


def walk(obj):
    yield obj
    if type(obj) in (tuple, list):
        for field in obj:
            yield from walk(field)


def direct(fn, items, key):
    return [fn(item) for item in items], len(items)


def reuse(fn, items, key):
    answers, cache = [], {}
    for item in items:
        k = item if key is None else key(item)
        if k not in cache:
            cache[k] = fn(item)
        answers.append(cache[k])
    return answers, len(cache)


def time_pair(fn, make, key, expected):
    # Never time a list that has already been hashed, compared or decoded.
    order = [direct, reuse]
    samples = {method: [] for method in order}
    for _ in range(7):
        for method in order:
            items = make()
            start = perf_counter_ns()
            result = method(fn, items, key)
            samples[method].append((perf_counter_ns() - start) / 1000)
            require(result[0] == expected, "timed answers")
            del result, items
        order.reverse()
    return tuple(median(samples[m]) for m in (direct, reuse))


def check(entry, spec, timing):
    name, fn, make, key = entry
    label, size, oracle = spec
    a, b = make(), make()
    require(name == label and type(a) is type(b) is list and len(a) == size, name)
    identities = set()
    for batch in (a, b):
        for obj in walk(batch):
            if type(obj) is int:
                continue
            require(type(obj) in (list, tuple, bytes) and id(obj) not in identities,
                    f"{name} shared input")
            identities.add(id(obj))
    footprint = sum(getsizeof(obj, 0) for obj in walk(a))
    require(footprint < 16*1024*1024, "oversize batch")
    expected, _ = direct(fn, a, key)
    got, calls = reuse(fn, b, key)
    require(64*calls == 19*size, "distinct keys")
    require(got == expected == list(map(oracle, a)), "wrong answer")
    require(a == b == make(), "mutation or nondeterminism")
    require(all(type(obj) in (tuple, bytes, int) for val in expected for obj in walk(val)),
            "mutable or unexpected output")
    if timing:
        baseline, cached = time_pair(fn, make, key, expected)
        print(f"{name:16} {size:4} rows  {calls:3} distinct  {footprint:9} B  "
              f"direct {baseline:8.1f} us  reuse {cached:8.1f} us  {baseline/cached:5.2f}x")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--time", action="store_true", help="also time fresh direct and dictionary runs")
    args = parser.parse_args()
    specs = (("l-wave-info", 512, wave_info), ("l-packbits", 192, strip_pixels),
             ("l-page-inflate", 128, page_data))
    for i, seed in enumerate((8147, -596229, (1 << 133) + 37)):
        entries = list(cases(seed))
        for entry, spec in zip(entries, specs, strict=True):
            check(entry, spec, args.time and i == 0)
    print("All three binary workloads passed on three seeds.")


if __name__ == "__main__":
    main()
