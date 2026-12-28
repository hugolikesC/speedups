"""Run with python3 -B check.py /path/to/trial.py after inspecting the target."""

import importlib.util
import sys

from competitor import competitor


def reference(payload):
    kind, settings, data = payload
    out = bytearray()
    if kind == "rgb":
        for x in data:
            color = settings[x]
            out.extend((color >> 16, color >> 8 & 255, color & 255))
    elif kind == "octal":
        for x in data:
            out.append(92)
            out.extend(format(x, "03o").encode("ascii"))
    elif kind == "sensor":
        zero, gain = settings
        for x in data:
            value = (x - zero) * gain
            out.extend((value & 255, value >> 8 & 255))
    else:
        assert kind == "varint"
        for x in data:
            while x >= 128:
                out.append((x & 127) | 128)
                x >>= 7
            out.append(x)
    return bytes(out)


def samples(target):
    for seed in (1, 2):
        yield from target.cases(seed).values()
    palette = tuple((x << 16) | ((255 - x) << 8) | (x ^ 85) for x in range(256))
    codes = bytes(range(256))
    for n in (0, 1, 2, 15, 16, 17, 127, 255, 256, 257, 512):
        data = (codes[::-1] + codes)[:n]
        yield "rgb", palette, data
        yield "octal", None, data
        yield "varint", None, data
        for settings in ((0, 1), (255, 128), (0, 128), (128, 127)):
            yield "sensor", settings, data
    yield "rgb", (0, 0xffffff) * 128, codes
    for data in (bytes(range(128)), b"\xff", b"\0\x80", b"\0\x7f\xff",
                 b"\0\x7f\x80", b"\0\x7f\x80\xff\x01\0\x02\0"):
        yield "varint", None, data * 300
    # Every adjacent byte pair under the full-alphabet marker path.
    for start in range(0, 256, 16):
        pairs = bytearray()
        for a in range(start, start + 16):
            for b in range(256):
                pairs.extend((a, b))
        yield "varint", None, bytes(pairs)


def main(path):
    spec = importlib.util.spec_from_file_location("review_target", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    total = 0
    for payload in samples(target):
        expected = reference(payload)
        for run in (target.direct, target.strong, target.optimized, competitor):
            actual = run(payload)
            assert type(actual) is bytes and actual == expected, (
                run.__name__, payload[0], len(payload[2]))
        total += 1
        if total <= 8:
            saved.append((actual, expected))
    assert all(a == b for a, b in saved)
    print(total, "payloads passed, including all 65536 byte adjacencies")


if __name__ == "__main__":
    main(sys.argv[1])
