"""Run python3 -B check.py path/to/trial.py with the reviewed trial."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv

from competitor import competitor


def check_type(answer, frames):
    assert type(answer) is tuple and len(answer) == len(frames)
    assert all(type(out) is bytes and len(out) == len(data)
               for out, data in zip(answer, frames))


def verify(trial, payload, controls=False):
    frames = payload[1]
    expected = trial.direct(payload)
    check_type(expected, frames)
    result = competitor(payload)
    check_type(result, frames)
    assert result == expected
    if controls:
        for method in (trial.strong, trial.optimized):
            other = method(payload)
            check_type(other, frames)
            assert result == other
    return result, expected


def edits(seed):
    rng = Random(seed)
    data = bytearray(int(rng.random() * 256) for _ in range(257))
    series = [bytes(data)]
    for i in range(64):
        for _ in range(1 + i % 5):
            data[int(rng.random() * len(data))] = int(rng.random() * 256)
        series.append(bytes(data))
        if i % 4 == 0:
            series.extend((series[0], series[-2], series[-1]))
    return tuple(series)


def boundaries(trial):
    raw = bytes(range(256))
    for tag in ("stock", "columns", "light"):
        verify(trial, (tag, ()))
        verify(trial, (tag, (b"", b"\0", b"", b"\0\0", raw, raw[::-1], raw,
                              raw[:-1] + b"\0", b"\0" * 256, raw + b"\0")))
    # Exercise ordinary motion, tabs, both resets and backspace at each column.
    cursor = b"".join(bytes((v,)) * 128 for v in range(256))
    controls = b"".join(b"\r" + b"." * s + bytes((v,))
                        for s in range(128) for v in (8, 9, 10, 13))
    verify(trial, ("columns", (cursor, controls, cursor)))

    signals = tuple(bytes(seq) for seq in product((87, 88, 168), repeat=7))
    holds = bytes((167,)) * 4096
    verify(trial, ("light", signals + (holds, b"\xa8" + holds + b"\0",
                                        raw + holds, holds + b"\xff")))

    # Old interior suffixes can be translated either exactly or only until
    # clipping. Exercise both signs, prior boundaries and the short-tail path.
    for length in (1, 63, 64, 65, 512):
        for move in (-12, -4, 0, 4, 12):
            suffix = bytes((128 + move,)) + bytes((128,)) * (length - 1)
            frames = tuple(bytes((128 + d,)) + suffix
                           for d in (0, 11, -10, 12, 0, -12, 3, -1))
            verify(trial, ("stock", frames))


def main(path):
    spec = spec_from_file_location("trace_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for job in jobs.values():
            saved.append(verify(trial, job, True))
        frames = edits(seed)
        for tag in ("light", "columns", "stock"):
            saved.append(verify(trial, (tag, frames)))
    boundaries(trial)
    assert all(answer == expected for answer, expected in saved)
    print("Eight generated jobs and all independent trace checks passed.")


if __name__ == "__main__":
    main(argv[1])
