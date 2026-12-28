"""Run python3 -B check.py path/to/trial.py on a trusted trial module."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from sys import argv

from workloads import cases, label, special


def load(path):
    spec = spec_from_file_location("chart_trial", Path(path))
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    return target


def inspect_answer(tracks, result):
    """Decode minimal encodings, then verify every cumulative endpoint."""
    assert type(result) is tuple and len(result) == len(tracks)
    for (marks, frames), record in zip(tracks, result):
        assert type(record) is tuple and len(record) == 2
        data, total = record
        assert type(data) is bytes and type(total) is int
        pos = visible = budget = 0
        for j in range(1, frames + 1):
            shift = value = 0
            while True:
                assert pos < len(data)
                part = data[pos]
                pos += 1
                value |= (part & 127) << shift
                if part < 128:
                    assert shift == 0 or part != 0
                    break
                shift += 7
            visible += value
            assert visible == j * marks // frames, (marks, frames, j, value, visible)
            budget += visible
        assert pos == len(data) and total == budget


def compare(target, payload):
    code, tracks = payload
    assert code == "index" and type(tracks) is tuple
    assert all(type(t) is tuple and len(t) == 2 and
               type(t[0]) is int and t[0] >= 0 and type(t[1]) is int and t[1] > 0
               for t in tracks)
    original = target.direct(payload)
    inspect_answer(tracks, original)
    assert len(repr(original)) < 1 << 20
    for fn in (special, target.strong, target.optimized):
        other = fn(payload)
        inspect_answer(tracks, other)
        assert other == original, (fn.__name__, tracks)
    return original


def main(target):
    names = label()
    assert type(names) is tuple and len(names) == len(set(names)) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    history = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for key, payload in jobs.items():
            assert type(payload) is tuple and len(payload) == 2
            assert len(repr(payload)) < 1 << 20
            answer = compare(target, payload)
            tracks = payload[1]
            history.append((tracks, answer, special(payload)))
            backwards = compare(target, ("index", tracks[::-1]))
            assert backwards == answer[::-1]
            print(seed, key, len(tracks), "layers", sum(n for _, n in tracks), "frames")
        if seed == 1:
            first = jobs
        else:
            assert all(first[k] != jobs[k] for k in jobs)

    compare(target, ("index", ()))
    demo = ((13, 5), (3, 5), (255, 2))
    assert compare(target, ("index", demo)) == (
        (bytes((2, 3, 2, 3, 3)), 37),
        (bytes((0, 1, 0, 1, 1)), 7),
        (bytes((127, 128, 1)), 382),
    )
    checked = 0
    for frames in range(1, 49):
        tracks = tuple((m, frames) for m in range(3 * frames + 1))
        compare(target, ("index", tracks))
        checked += len(tracks)

    # Force both sides of an encoding boundary, sparse and almost full
    # schedules, common factors and short or highly unequal adjacent runs.
    for frames in (2, 11, 12, 13, 64, 89, 233):
        tracks = tuple((q * frames + extra, frames)
                       for q in (0, 1, 126, 127, 128, 16383, (1 << 210) - 1)
                       for extra in (0, 1, frames // 2, frames - 1))
        compare(target, ("index", tracks))
        checked += len(tracks)
    compare(target, ("index", ((1 << 252, 1), ((1 << 254) - 1, 2))))
    for tracks, old, saved in history:
        inspect_answer(tracks, saved)
        assert old == saved
    print(checked, "small and boundary schedules plus large integers and saved answers passed")


if __name__ == "__main__":
    if len(argv) != 2 or not __debug__:
        raise SystemExit(__doc__)
    main(load(argv[1]))
