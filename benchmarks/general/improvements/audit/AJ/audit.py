"""Check byte-stream state, ordered emissions and the cost of nested periods."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, source):
    spec = spec_from_file_location(name, source)
    if spec is None or spec.loader is None:
        raise ValueError("Expected a Python source file")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    tag, initial, data = payload
    out = bytearray()
    if tag == "screen":
        # Every new multiple of 255 generates a white pixel.
        mass = initial
        whites = 0
        for value in data:
            mass += value
            crossed = mass // 255
            out.append(255 * (crossed - whites))
            whites = crossed
        return mass % 255, whites, bytes(out)
    if tag == "frames":
        free = 255 - initial
        waste = 0
        for size in data:
            if size > free:
                out.append(255 - free)
                waste += free
                free = 255
            free -= size
        return 255 - free, waste, bytes(out)
    if tag == "export":
        quotes = initial
        count = 0
        for value in data:
            if value == 34:
                quotes += 1
            if value == 44 and quotes % 2 == 0:
                value = 9
                count += 1
            out.append(value)
        return quotes % 2, count, bytes(out)
    raise ValueError(tag)


def require(label, payload, observed, expected):
    if (type(observed) is not tuple or
            tuple(map(type, observed)) != (int, int, bytes) or
            observed != expected):
        raise AssertionError((label, payload, observed, expected))


def whole_tile(payload, direct):
    """Try one exact whole-stream certificate before expanding flat bands."""
    tag, initial, data = payload
    n = len(data)
    if tag != "screen" or n < 64 or not data.startswith(data[:1] * 16):
        return None
    width = data.find(data[:24], 1, min(1024, n // 2) + 24)
    if width < 1 or n % width:
        return None
    if not data.startswith(memoryview(data)[:-width], width):
        return None
    state, count, fragment = direct((tag, initial, data[:width]))
    if state != initial:
        return None
    copies = n // width
    return state, count * copies, fragment * copies


def small_cases():
    for used in range(256):
        yield "frames", used, b""
        exact = bytes((255 - used, 0, 1, 255, 0))
        yield "frames", used, exact
        yield "frames", used, exact * 67
    for length in (1, 2, 3):
        for word in product((0, 1, 127, 128, 254, 255), repeat=length):
            for used in (0, 255):
                yield "frames", used, bytes(word) * 97

    for quoted in (0, 1):
        for size in range(5):
            for word in product((0, 9, 34, 44), repeat=size):
                for copies in (1, 65, 66):
                    yield "export", quoted, bytes(word) * copies

    for initial in range(255):
        yield "screen", initial, b""
        yield "screen", initial, bytes((255 - initial, 0, 255, 1, 254))
        # Every possible stride, including the scalar/column boundary,
        # full cycles and partial cycles.
        word = bytes((0, 255, 0, 254 - initial))
        for copies in (16, 17, 254, 255, 256):
            yield "screen", initial, word * copies

    for tone in (0, 1, 254, 255):
        for length in (15, 16, 17, 63, 64, 65, 254, 255, 256, 4095, 4096, 4097):
            band = bytes([tone]) * length
            yield "screen", 254, band
            yield "screen", 0, band + b"\x7f\x80" * 39 + band


def distributions():
    # A flat header followed by a two-tone texture. Each word has total
    # intensity 64 * 255, so all 255 starting residuals repeat exactly.
    tile = bytes([131]) * 16 + bytes([1, 253]) * 56
    for initial in range(255):
        yield "screen", initial, tile * 3
    for copies in (1, 2, 31, 32, 33, 128):
        yield "screen", 137, tile * copies
    stream = tile * 33
    for i in (0, 15, 16, 23, 127, 128, 193, 4095, 4096, len(stream) - 1):
        yield "screen", 137, stream[:i] + bytes([stream[i] ^ 1]) + stream[i + 1:]
    # Reject an incomplete last copy, a drifting residual and a spurious
    # short anchor. The ordinary implementation handles each fallback.
    yield "screen", 137, stream[:-1]
    yield "screen", 137, (tile[:-1] + b"\xfc") * 33
    yield "screen", 137, (bytes(32) + tile) * 33
    for tag, initial in (("screen", 137), ("frames", 255), ("export", 1)):
        word = b'x' * 30 + b'",,\x00\xff' + bytes(range(27))
        data = word * 41 + b'!"' + word * 67
        yield tag, initial, data


class Trace(bytes):
    """Count logical suffix lengths in a separate diagnostic replay."""

    def __new__(cls, data, log):
        obj = super().__new__(cls, data)
        obj.log = log
        return obj

    def __getitem__(self, index):
        value = super().__getitem__(index)
        return Trace(value, self.log) if isinstance(index, slice) else value

    def lstrip(self, chars=None):
        rest = super().lstrip(chars)
        self.log.append((len(self), len(rest)))
        return Trace(rest, self.log)


def work_witness(job, original, candidate):
    tag, initial, data = job
    n = len(data)
    expected = reference(job)
    require("chunk cache", job, original.strong(job), expected)
    require("state replay", job, original.optimized(job), expected)
    log = []
    traced = candidate((tag, initial, Trace(data, log)))
    require("diagnostic replay", job, traced, expected)
    lengths = []
    for pos in range(0, n, 128):
        window = min(4096, n - pos)
        lengths.extend(((window, window - 16), (window - 16, window - 17)))
    if log != lengths:
        raise AssertionError(("flat-band model changed", log[:4], len(log)))
    suffix_lengths = sum(after for _, after in log)
    # The second strip stops at the first single tone. The remaining
    # 112 bytes are 56 copies of a two-byte word with stride 254.
    copies = n // 128
    ramps = 255 * 255 + copies * 255 * (56 * 254 // 255 + 2)
    rendered = []

    def record(payload):
        rendered.append(len(payload[2]))
        return original.direct(payload)

    require("whole tile", job, whole_tile(job, record), expected)
    if rendered != [128]:
        raise AssertionError(("unexpected tile work", rendered))
    print("screen bytes", n, "strips", len(log), "suffix bytes", suffix_lengths,
          "modeled ramp bytes", ramps, "guard scalar bytes", sum(rendered),
          "guard shifted comparison bytes", n - 128)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Pass trial.py and improved.py in that order")
    original = load("stream_original", sys.argv[1])
    candidate = load("stream_candidate", sys.argv[2]).improved
    counts = dict(frames=0, export=0, screen=0)
    retained = []
    hits = 0

    def check(job):
        nonlocal hits
        expected = reference(job)
        direct = original.direct(job)
        actual = candidate(job)
        require("original", job, direct, expected)
        require("candidate", job, actual, expected)
        tile = whole_tile(job, original.direct)
        if tile is not None:
            require("whole tile", job, tile, expected)
            hits += 1
        retained.append((job, expected, direct, actual, tile))
        counts[job[0]] += 1
        return actual

    for job in small_cases():
        check(job)
    splits = 0
    for job in distributions():
        tag, initial, data = job
        expected = check(job)
        if len(data) == 128 * 128:
            work_witness(job, original, candidate)
        if len(data) < 4000:
            continue
        for pos in (0, 15, 16, 17, 127, 128, 193, 4095, 4096, len(data) - 1, len(data)):
            if pos > len(data):
                continue
            state, a, left = check((tag, initial, data[:pos]))
            final, b, right = check((tag, state, data[pos:]))
            require("split", job, (final, a + b, left + right), expected)
            splits += 1
    for job, expected, direct, actual, tile in retained:
        require("saved original", job, direct, expected)
        require("saved candidate", job, actual, expected)
        if tile is not None:
            require("saved whole tile", job, tile, expected)
    print("passed", counts, "retained jobs", len(retained),
          "splits", splits, "whole-tile hits", hits)


if __name__ == "__main__":
    main()
