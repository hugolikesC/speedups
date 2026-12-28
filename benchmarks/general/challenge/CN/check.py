"""Run against the reviewed trial.py passed as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor, _curve


def equal(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for got, want in zip(actual, expected):
            equal(got, want)
    else:
        assert actual == expected


def work(job, answer):
    kind, data, initial, edits = job
    state = list(initial)
    paths, keys = [], []
    for field, value in edits:
        state[field] = value
        selector, switch = state[0], state[4]
        arg = state[selector + 1]
        if kind == "lines":
            second = state[4 + switch] if switch else 0
            key = (arg, second)
            path = (selector, arg, switch, second)
        elif kind == "servers":
            second = state[selector + 5] if switch else None
            key = (arg + 1, None) if second == 0 else (arg, second)
            path = (selector, arg, switch, second)
        else:
            second = state[5] if switch else 0
            third = state[7] if state[6] else 0
            key = (arg, second, third)
            path = (selector, arg, switch, second, state[6], third)
        keys.append(key)
        paths.append(path)
    tree = len(paths) if len(set(paths[:12])) == 12 else len(set(paths))
    by_key = dict(zip(keys, answer[0]))
    assert all(value == by_key[k] for k, value in zip(keys, answer[0]))
    inner = sum(map(len, by_key.values())) if kind == "lines" else len(data) * len(by_key)
    return len(edits), tree, len(by_key), inner


def more_cases():
    for seed in (1, 2):
        rng = Random(seed)
        lengths = tuple(rng.randint(1, 9) for _ in range(37))
        for words in ((), (9,), (9, 3, 1, 4), lengths):
            edits = tuple((1, width) for width in range(9, 55))
            edits += ((4, 1), (0, 1), (4, 2), (6, 3), (0, 0), (4, 0)) * 3
            yield "lines", words, (0, 12, 16, 16, 0, 2, 3), edits

        shifts = (0, 2, 3, 1, 0, 0, 3, 7)
        for jobs in ((), ((0, 0),) * 5,
                     tuple((i // 3, rng.randrange(7)) for i in range(40))):
            yield "servers", jobs, shifts, ((4, 1), (0, 1), (4, 0), (0, 0),
                                           (4, 1), (5, 8), (5, 0), (0, 2)) * 3

        for pixels in (b"", bytes(range(256)), bytes(reversed(range(256)))):
            settings = (0, 2, 7, 255, 0, 5, 0, 7)
            edits = ((4, 1), (5, -17), (6, 1), (0, 1), (5, 9), (6, 0),
                     (0, 2), (3, 257), (5, -300), (5, 300), (5, 0), (6, 1))
            yield "gray", pixels, settings, edits
            yield "gray", pixels, settings, ()


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    print("seed case edits tree_renders projected_renders lines_or_items")
    for seed in (1, 2):
        for name, payload in target.cases(seed).items():
            ref = target.direct(payload)
            answer = competitor(payload)
            for result in (answer, target.strong(payload), target.optimized(payload)):
                equal(result, ref)
            saved.append((answer, ref))
            print(seed, name, *work(payload, ref))
    for payload in more_cases():
        ref = target.direct(payload)
        answer = competitor(payload)
        equal(answer, ref)
        saved.append((answer, ref))
    for result, expected in reversed(saved):
        equal(result, expected)
    for n in range(1, 258):
        table = _curve(n)
        assert len(table) == 256
        for x, value in enumerate(table):
            index = (x * n + 127) // 255
            assert value == (255 * index + n // 2) // n
    print(len(saved), "complete jobs passed, including saved results and exact types")


if __name__ == "__main__":
    main(sys.argv[1])
