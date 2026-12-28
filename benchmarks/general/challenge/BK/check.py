"""Run python3 -B check.py /path/to/trial.py against the reviewed submission."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor


def reference(job):
    tag, initial, raw, edits = job
    # Compose tile commands as permutations of the four corners.
    orientations = tuple(tuple((r + sign * x) % 4 for x in range(4))
                         for sign in (1, -1) for r in range(4))
    lookup = {v: i for i, v in enumerate(orientations)}
    answers = []
    for a, b, chunk in ((0, 0, b""),) + edits:
        raw = raw[:a] + chunk + raw[b:]
        state = initial
        out = bytearray()
        for token in raw:
            if tag == "week":
                state = (state + token) % 7
            elif tag == "duty":
                state ^= token
            elif tag == "peak":
                state = max(state, token)
            else:
                frame = orientations[state]
                state = lookup[tuple(frame[x] for x in orientations[token])]
            out.append(state)
        answers.append(bytes(out))
    return tuple(answers)


def verify(got, expected):
    assert type(got) is tuple and all(type(part) is bytes for part in got)
    assert got == expected


def pairs():
    for tag, size, tail in (
        ("week", 7, bytes([1]) * 7),
        ("duty", 16, bytes(i ^ (i - 1) for i in range(1, 16))),
        ("tile", 8, bytes((1, 1, 1, 1, 4, 1, 1, 1))),
        ("peak", 16, bytes(range(16))),
    ):
        for old in range(size):
            data = bytes([old]) + tail
            for new in range(size):
                yield tag, 0, data, ((0, 1, bytes([new])), (0, 1, bytes([old])))


def varied(seed):
    rng = Random(seed)
    for tag, states, tokens in (("week", 7, 256), ("tile", 8, 8),
                                ("duty", 16, 16), ("peak", 16, 16)):
        def draw(n):
            return bytes(rng.randrange(tokens) for _ in range(n))

        for n in (0, 1, 63, 64, 65, 127, 128, 129, 4095, 4096, 4097, 8257):
            mid = n // 2
            yield (tag, rng.randrange(states), draw(n),
                   ((mid, mid, draw(65)), (0, n + 65, b""), (0, 0, b"")))
        changes = []
        n = 200
        for _ in range(80):
            a = rng.randrange(n + 1)
            b = rng.randrange(a, min(a + 12, n) + 1)
            piece = draw(rng.randrange(12))
            changes.append((a, b, piece))
            n += len(piece) - (b - a)
        yield tag, 0, draw(200), tuple(changes)
    yield "peak", 2, bytes((15, 1, 4, 2, 11)), ((0, 1, b""), (3, 4, b""))
    yield "week", 6, b"\xff" * 64, ((1, 1, b"\xff" * 4097),)


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        for job in target.cases(seed).values():
            expected = reference(job)
            for solve in (target.direct, target.strong, target.optimized, competitor):
                answer = solve(job)
                verify(answer, expected)
                saved.append((answer, expected))
        for job in varied(seed):
            verify(competitor(job), reference(job))
    for job in pairs():
        verify(competitor(job), reference(job))
    for answer, expected in saved:
        verify(answer, expected)
    print("Complete ordered traces, types and saved replies passed")


if __name__ == "__main__":
    main(sys.argv[1])
