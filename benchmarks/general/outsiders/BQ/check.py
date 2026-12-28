"""Run with the reviewed trial.py path as the first argument."""

import importlib.util
import sys

from workloads import cases, label, special


def load_trial(path):
    spec = importlib.util.spec_from_file_location("trial_under_test", path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    return trial


def check(trial, frames, depot=False):
    payload = ("motion", frames)
    expected = []
    away = area = 0
    for frame in frames:
        for event in frame:
            away += event - 128
            if depot:
                assert away >= 0
            area += away
        expected.append((away, area))
    expected = tuple(expected)
    for method in (special, trial.direct, trial.strong, trial.optimized):
        answer = method(payload)
        assert type(answer) is tuple and len(answer) == len(frames)
        assert all(type(pair) is tuple and len(pair) == 2 and
                   all(type(x) is int for x in pair) for pair in answer)
        assert answer == expected, (method.__name__, answer, expected)
    return expected


def generated(trial):
    names = label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    jobs = cases(1), cases(2)
    for seed, batch in enumerate(jobs, 1):
        assert type(batch) is dict and tuple(batch) == ("ordinary", "adverse")
        assert batch == cases(seed)
        for name, payload in batch.items():
            assert type(payload) is tuple and len(payload) == 2
            assert len(repr(payload)) < 2**20
            kind, frames = payload
            assert type(kind) is str and kind == "motion"
            assert type(frames) is tuple and len(frames) == 14
            assert all(type(frame) is bytes and len(frame) == 1440 for frame in frames)
            answer = check(trial, frames, True)
            if name == "ordinary":
                assert answer[5][0] == answer[12][0] == 0
                assert answer[5] == answer[6] and answer[12] == answer[13]
            else:
                assert answer[-1][0] > 0
            print(seed, name, "non-neutral minutes", sum(len(d) - d.count(128) for d in frames),
                  "last reply", answer[-1])
    for name in jobs[0]:
        assert jobs[0][name] != jobs[1][name]
        assert special(jobs[0][name]) != special(jobs[1][name])


def edges(trial):
    idle = bytes([128])
    gain = bytes([129])
    loss = bytes([127])
    assert check(trial, (gain + idle, b"", idle + loss)) == ((1, 2), (1, 2), (0, 3))
    assert check(trial, (gain, gain, gain)) == ((1, 1), (2, 3), (3, 6))
    assert check(trial, ()) == ()
    check(trial, (b"", b"", bytes(range(256)), bytes(range(256)), idle * 1440))
    check(trial, (gain + idle * 7, gain + idle * 6, idle * 7 + loss, b"\x00\xff"))
    periodic = (gain + loss * 2 + idle * 5) * 211
    variant = periodic[:1137] + gain + periodic[1138:]
    assert periodic != variant
    check(trial, (periodic, variant, periodic, b"", idle * 1023, idle * 1024))
    data = periodic + variant
    parts = (data[:51], data[51:1538], data[1538:])
    assert check(trial, parts)[-1] == check(trial, (data,))[0]


if __name__ == "__main__":
    target = load_trial(sys.argv[1])
    edges(target)
    generated(target)
    print("All ordered replies and exact types matched")
