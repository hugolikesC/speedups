"""Run with python3 -B check.py path/to/trial.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            exact(x, y)
    else:
        assert type(actual) is int and actual == expected, (actual, expected)


def samples(seed):
    draw = Random(seed).random

    def raw(n, alphabet=256):
        return bytes(int(draw() * alphabet) for _ in range(n))

    sizes = (0, 1, 7, 31, 48, 49, 96, 255, 256, 767, 768, 769, 1023, 1024, 3073)
    for kind in ("motion", "palette"):
        bound = 16 if kind == "palette" else 256
        yield kind, tuple(raw(n, bound) for n in sizes)
        for width in (1, 2, 7, 8, 31, 72, 181, 257):
            unit = raw(width, bound)
            count = max(5, 2500 // width)
            frame = raw(48, bound) + unit * count + raw(48 + width - 1, bound)
            frames = [frame]
            for j in (0, 47, 48, 55, 48 + width * 3 - 1,
                      48 + width * (count // 2), 48 + width * count - 1,
                      48 + width * count, len(frame) - 1):
                frames.append(frame[:j] + bytes([frame[j] ^ 1]) + frame[j + 1:])
            # Two bad tiles exercise the suffix certificate.
            altered = bytearray(frame)
            for i in (2, count - 1):
                altered[48 + width * i] ^= 1
            frames.extend((bytes(altered), b"", frame))
            yield kind, tuple(frames)
        yield kind, (b"\x00" * 128 + raw(1200, bound), b"\x01" * 4096)
    for kind in ("motion", "palette", "lines"):
        yield kind, ()
        yield kind, (b"", b"", b"")
    yield "motion", (b"\xff" * 1337, b"\x80" * 799, b"", b"\0" * 2176)
    yield "lines", (b"abc", b"", b"\n", b"\n\n", b"a\r\nb", b"c" * 1536,
                    b"def\n" + b"x\n" * 513 + b"end", b"tail", b"\n")
    for unit in (b"\n", b"ab\n", b"a\n\n", b"\x00a\nbc\n", b"aaaaaaaab\n" * 2 + b"c\n"):
        frame = b"start\n" + unit * 360 + b"tail"
        index = len(frame) // 2
        yield "lines", (b"lead", frame, frame[:index] + b"!\n" + frame[index:],
                        frame + b"\n", b"\nend", b"")
    yield "lines", tuple(raw(n) for n in sizes)


def main(path):
    spec = spec_from_file_location("target", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    count = frames = 0
    for seed in (1, 2):
        for payload in target.cases(seed).values():
            expected = target.direct(payload)
            actual = competitor(payload)
            exact(actual, expected)
            exact(actual, target.strong(payload))
            exact(actual, target.optimized(payload))
            saved.append((actual, expected))
        for payload in samples(seed):
            exact(competitor(payload), target.direct(payload))
            count += 1
            frames += len(payload[1])
    for actual, expected in saved:
        exact(actual, expected)
    print("Passed 8 generated jobs and", count, "extra jobs with", frames, "extra frames.")


if __name__ == "__main__":
    if not __debug__ or len(argv) != 2:
        raise SystemExit(__doc__)
    main(argv[1])
