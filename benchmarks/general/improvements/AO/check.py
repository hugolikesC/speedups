"""Check two manually reviewed modules against an independent record encoder."""

import importlib.util
import sys

from improved import improved, _repeat_unit


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    kind, settings, data = payload
    result = bytearray()
    if kind == "rgb":
        for code in data:
            rgb = settings[code]
            result.extend((rgb >> 16, (rgb >> 8) & 255, rgb & 255))
    elif kind == "octal":
        for code in data:
            result.extend((92, 48 + (code >> 6), 48 + ((code >> 3) & 7), 48 + (code & 7)))
    elif kind == "sensor":
        zero, gain = settings
        for code in data:
            high, low = divmod((code - zero) * gain, 256)
            result.extend((low, high % 256))
    elif kind == "varint":
        for code in data:
            while code >= 128:
                result.append(128 | (code & 127))
                code >>= 7
            result.append(code)
    else:
        raise ValueError(kind)
    return bytes(result)


def extra_cases():
    palette = tuple((x << 16) | ((255 - x) << 8) | ((x * 53) % 256) for x in range(256))
    gray = tuple(x * 0x010101 for x in range(256))
    alphabet = bytes(range(256))
    samples = bytes((0, 127, 255, 1, 128, 254, 2, 126)) + alphabet[::-1] + alphabet
    for size in (0, 1, 7, 15, 16, 17, 255, 256, 257, 511, 512, 513):
        for kind, settings in (("rgb", palette), ("octal", None),
                               ("sensor", (255, 128)), ("varint", None)):
            yield "edge", (kind, settings, samples[:size])

    for zero in (0, 1, 127, 128, 254, 255):
        for gain in (1, 2, 63, 127, 128):
            yield "calibration", ("sensor", (zero, gain), alphabet)
    for colors in (gray, (0,) * 256, (0xffffff,) * 256, (0x007fff,) * 256):
        yield "palette", ("rgb", colors, samples)

    for name, data in (("repeat", alphabet * 32),
                       ("last-change", alphabet * 31 + alphabet[:-1] + b"\xfe"),
                       ("middle-change", alphabet * 16 + b"\xff" + alphabet[1:] + alphabet * 15),
                       ("single", b"\x80" * 3072),
                       ("partial", b"\x7f\xff\x00" * 256 + b"\x7f"),
                       ("fragment", b"\xff\x01\x7f" * 703 + b"\x00\x7f"),
                       ("period-over-limit", (alphabet + b"\x83") * 5)):
        for kind, settings in (("rgb", palette), ("octal", None),
                               ("sensor", (128, 128)), ("varint", None)):
            yield name, (kind, settings, data)

    for data in (alphabet[:128] * 5, alphabet[128:] * 3, b"\x7f" * 700 + b"\xff",
                 alphabet.replace(b"\x7f", b""), b"\xff\x00\xff\x01\x7f\x7f\x02\x00"):
        yield "markers", ("varint", None, data)
    yield "dense-escape", ("varint", None, b"\x7f" * 512 + b"\x00" * 511 + b"\x80")

    # All 65,536 ordered byte pairs, divided into small independent jobs.
    for start in range(0, 256, 16):
        data = bytes(z for x in range(start, start + 16) for y in range(256) for z in (x, y))
        yield "adjacent", ("varint", None, data)


def main(original_path, challenge_path):
    original = load("original_expander", original_path)
    challenge = load("challenger_expander", challenge_path)
    methods = (original.direct, original.strong, original.optimized, challenge.competitor, improved)
    jobs = [("seed-" + str(seed), case)
            for seed in (1, 2) for case in original.cases(seed).values()]
    jobs.extend(extra_cases())
    print("case kind bytes-in unit copies tail bytes-out")
    failures = []
    for number, (label, payload) in enumerate(jobs, 1):
        expected = reference(payload)
        kind, _, data = payload
        unit, copies, tail = _repeat_unit(data)
        assert unit * copies + tail == data
        if label == "repeat":
            assert (len(unit), copies) == (256, 32)
        if label == "last-change":
            assert (len(unit), copies, len(tail)) == (256, 31, 256)
        if label in ("middle-change", "period-over-limit"):
            assert copies == 1
        if label in ("seed-1", "seed-2", "repeat", "last-change", "middle-change", "dense-escape"):
            print(label, kind, len(data), len(unit), copies, len(tail), len(expected))
        for method in methods:
            try:
                reply = method(payload)
                if type(reply) is not bytes or reply != expected:
                    failures.append((number, label, kind, method.__name__, "wrong type or bytes"))
            except Exception as exc:
                failures.append((number, label, kind, method.__name__, repr(exc)))
    for failure in failures:
        print("FAIL", *failure)
    print(len(jobs), "jobs", len(jobs) * len(methods), "full comparisons", len(failures), "failures")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main(*sys.argv[1:])
