"""Run with the path to the reference trial.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def _reference(job):
    tag, initial, original, edits = job
    assert tag == "peak" and type(initial) is int and 0 <= initial < 16
    assert type(original) is bytes and all(x < 16 for x in original)
    assert type(edits) is tuple

    def replay(data):
        state = initial
        history = bytearray()
        for value in data:
            state = max(state, value)
            history.append(state)
        return bytes(history)

    data = original
    result = [replay(data)]
    for edit in edits:
        assert type(edit) is tuple
        a, b, insert = edit
        assert type(a) is type(b) is int and 0 <= a <= b <= len(data)
        assert type(insert) is bytes and all(x < 16 for x in insert)
        data = data[:a] + insert + data[b:]
        result.append(replay(data))
    return tuple(result)


def _verify(target, job):
    expected = _reference(job)
    for method in (target.direct, target.strong, target.optimized, special):
        result = method(job)
        assert type(result) is tuple and all(type(t) is bytes for t in result)
        assert result == expected, (method.__name__, job)
    return result, expected


def _edges():
    yield ("peak", 0, b"", ())
    yield ("peak", 15, b"", ((0, 0, bytes(30)), (0, 30, b""), (0, 0, b"")))
    # Replace the early maximum with a lower level. The hidden levels differ.
    yield ("peak", 0, bytes((5, 1, 4, 6, 2)),
           ((0, 1, bytes((2,))), (1, 2, bytes((9, 9))), (0, 6, b"")))
    for length in (1, 24, 25, 50):
        body = bytes(i % 16 for i in range(length))
        yield ("peak", 3, body,
               ((0, 0, bytes((12,))), (1, 1, b""), (1, length + 1, body),
                (length + 1, length + 1, body[::-1]), (0, 1, b"")))
    for old in range(16):
        body = bytes((old,)) + bytes(28) + bytes(range(16))
        for new in range(16):
            yield "peak", 0, body, ((0, 1, bytes((new,))), (0, 1, b""))


def main(path):
    spec = spec_from_file_location("reference_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved = []
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and previous.get(name) != job
            result, expected = _verify(target, job)
            assert max(len(repr(job)), len(repr(result))) < 2**20
            saved.append((result, expected))
        previous = jobs
    for job in _edges():
        _verify(target, job)
    assert all(result == expected for result, expected in saved)
    print("Both seeds, full histories and splice checks passed.")


if __name__ == "__main__":
    main(argv[1])
