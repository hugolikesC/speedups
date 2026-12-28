"""Offline checks for the prefix-fold trials. No measurements of time."""

from itertools import product
from random import Random

import trial


def simple(value, depth=0):
    if type(value) is tuple:
        return depth < 12 and all(simple(x, depth + 1) for x in value)
    if type(value) is str:
        return value.isascii()
    if type(value) is int:
        return value.bit_length() <= 256
    return value is None or type(value) in (bool, bytes)


def oracle(tag, prefix):
    if tag == "press":
        print_end = bind_end = 0
        for arrival, p, b in prefix:
            if print_end < arrival:
                print_end = arrival
            print_end += p
            if bind_end < print_end:
                bind_end = print_end
            bind_end += b
        return print_end, bind_end
    if tag == "wrap":
        lines = [0]
        for width in prefix:
            if width == 0:
                lines.append(0)
            elif not lines[-1]:
                lines[-1] = width
            elif lines[-1] + 1 + width > 40:
                lines.append(width)
            else:
                lines[-1] += width + 1
        return len(lines) - 1, lines[-1]
    assert tag == "blend"
    color = [255] * 3
    for stroke in prefix:
        for channel in range(3):
            change = (stroke[channel] - color[channel]) * stroke[3]
            color[channel] += (change + 127) // 255
    return tuple(color)


def verify(payload):
    tag, data, events = payload
    expected = []
    for event in events:
        if type(event) is int:
            expected.append(oracle(tag, data[:event]))
        else:
            i, value = event
            data = data[:i] + (value,) + data[i + 1:]
    expected = tuple(expected)
    old = repr(payload)
    for method in (trial.optimized, trial.strong, trial.direct):
        answers = method(payload)
        assert simple(answers) and answers == expected
        assert repr(payload) == old
    return expected


def tally(payload, expected):
    data, events, start, step = trial._job(payload)
    counts = []
    for method in (trial._direct, trial._prefix, trial._repair):
        calls = 0

        def counted(state, token):
            nonlocal calls
            calls += 1
            return step(state, token)

        assert method(data, events, start, counted) == expected
        counts.append(calls)
    assert counts[2] <= counts[1] <= counts[0]
    return tuple(counts)


def boundaries():
    for tag in ("press", "wrap", "blend"):
        verify((tag, (), ()))
        verify((tag, (), (0, 0)))
    verify(("wrap", (20, 19, 2, 0), (2, 3, (1, 20), 2, 3, 4, 0)))
    verify(("blend", ((0, 1, 2, 255), (1, 2, 3, 0)),
            (1, 2, (0, (80, 120, 25, 127)), 1, 2, 0)))
    # A late independent edit must survive convergence at an earlier one.
    verify(("press", ((0, 2, 2), (20, 2, 2), (25, 2, 2)),
            (3, (2, (25, 4, 3)), (0, (0, 3, 1)), 1, 2, 3, 3)))
    # Exercise reads just before, at and beyond the run limit.
    for k in (11, 12, 13, 31):
        payload = ("press", ((1, 3, 2),) * 32,
                   (32, (0, (1, 5, 2)), (24, (1, 6, 3)), k, 1, 27, 32))
        tally(payload, verify(payload))

    alphabet = (0, 1, 2, (0, 0), (0, 22), (1, 0), (1, 22))
    for events in product(alphabet, repeat=5):
        verify(("wrap", (22, 0), events))


def mixed(seed):
    random = Random(seed).random
    for n in (1, 11, 12, 13, 64, 128):
        for _ in range(8):
            data = tuple(int(random() * 41) for _ in range(n))
            edits = []
            for _ in range(80):
                if random() < 0.55:
                    edits.append((int(random() * n), int(random() * 41)))
                else:
                    edits.append(int(random() * (n + 1)))
            payload = ("wrap", data, tuple(edits))
            tally(payload, verify(payload))


def main():
    names = trial.label()
    assert type(names) is tuple and len(set(names)) == len(names) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    boundaries()
    saved = []
    cases = [trial.cases(seed) for seed in (1, 2)]
    for seed, jobs in enumerate(cases, 1):
        mixed(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        assert jobs == trial.cases(seed)
        for name, payload in jobs.items():
            assert simple(payload) and payload != cases[2 - seed][name]
            expected = verify(payload)
            assert max(len(repr(x)) for x in (payload, expected)) < 2**20
            saved.append((payload, expected, trial.optimized(payload)))
            print(seed, name, len(expected), *tally(payload, expected))
    for payload, expected, old in reversed(saved):
        assert old == expected == trial.optimized(payload)
    print("checks passed")


if __name__ == "__main__":
    main()
