"""Pass the inspected trial.py file path as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor


def scalar(payload):
    kind, context, program, edits = payload
    current = list(program)
    answers = []
    for version in range(len(edits) + 1):
        if version:
            i, code = edits[version - 1]
            current[i] = code
        inputs = context[0] if kind == "sprite" else range(256)
        out = bytearray()
        for x in inputs:
            for code in current:
                if kind == "route":
                    r, c = divmod(x, 16)
                    dr, dc = ((-1, 0), (1, 0), (0, -1), (0, 1))[code]
                    y = ((r + dr) % 16) * 16 + (c + dc) % 16
                    if not (context[x] or context[y]):
                        x = y
                elif kind == "stock":
                    new = x + context[code]
                    if new >= 0:
                        x = min(255, new)
                else:
                    a, b = context[1][code]
                    if x == a:
                        x = b
                    elif x == b:
                        x = a
            out.append(x)
        answers.append(bytes(out))
    return tuple(answers)


def toys(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    board = bytes(int(i in (0, 1, 15, 16, 240, 255) or pick(7) == 0)
                  for i in range(256))
    stock = (255, -255, 0, -7, 3, 3, -1)
    swaps = (b"ab", b"bc", b"ba", b"cc", b"de", b"\x00\xff")
    pixels = b"abcdeacb\x00\xff"
    for kind, context, choices in (
        ("route", board, 4), ("stock", stock, len(stock)),
        ("sprite", (pixels, swaps), len(swaps))
    ):
        for n in (1, 2, 3, 4, 5, 7, 8, 13, 18, 29, 31, 32, 33, 44, 97, 98, 99):
            program = bytes(pick(choices) for _ in range(n))
            edits = ((0, program[0]), (n - 1, 0), (0, 1), (n // 2, 2),
                     (0, program[0]), (n - 1, choices - 1))
            yield kind, context, program, edits
            yield kind, context, program, ()
    # An apparently dead change becomes visible after replacing a later reset.
    yield "stock", (1, 2, 255), bytes([0, 0, 0, 2]), ((0, 1), (3, 1))
    yield "stock", tuple(range(-128, 128)), bytes([255, 0, 254]), ((1, 128),)
    yield "route", b"\x01" * 256, b"\x03" * 35, ((34, 0), (1, 2))
    yield "sprite", (b"", swaps), bytes([0, 1, 2]), ((1, 0),)
    yield "sprite", (bytes(range(256)), swaps), bytes([1, 0, 1, 4, 5]), ((1, 2), (2, 0))


def exact(answer, expected):
    assert type(answer) is tuple and all(type(x) is bytes for x in answer)
    assert answer == expected


def main(path):
    spec = spec_from_file_location("submitted", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    count = 0
    for seed in (1, 2):
        batch = trial.cases(seed)
        assert tuple(batch) == ("first", "second", "third", "adverse")
        for payload in batch.values():
            expected = trial.direct(payload)
            exact(trial.strong(payload), expected)
            exact(trial.optimized(payload), expected)
            answer = competitor(payload)
            exact(answer, expected)
            assert len(answer) == 1 + len(payload[3])
            saved.append((answer, expected))
        for payload in toys(seed):
            expected = scalar(payload)
            exact(competitor(payload), expected)
            exact(trial.optimized(payload), expected)
            count += 1
    for old, expected in saved:
        exact(old, expected)
    print(len(saved), "full jobs and", count, "scalar differential checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the trial.py file path")
    main(sys.argv[1])
