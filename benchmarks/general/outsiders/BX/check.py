"""Run with the path to the reviewed trial.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from workloads import cases, label, special


def reference(job):
    _, threshold, initial, updates = job
    samples = list(initial)

    def trim():
        return next((j for j in range(len(samples) - 2)
                     if sum(samples[j:j + 3]) > threshold), -1)

    result = [trim()]
    for i, sample in updates:
        samples[i] = sample
        result.append(trim())
    return tuple(result)


def main(path):
    spec = spec_from_file_location("subject", path)
    subject = module_from_spec(spec)
    spec.loader.exec_module(subject)
    methods = (special, subject.direct, subject.strong, subject.optimized)

    def verify(job):
        expected = reference(job)
        for method in methods:
            actual = method(job)
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == expected, (method.__name__, job, actual, expected)
        return expected

    descriptions = label()
    assert type(descriptions) is tuple and len(descriptions) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in descriptions)
    for seed in (1, 2):
        examples = cases(seed)
        assert tuple(examples) == ("ordinary", "adverse")
        assert examples == cases(seed)
        for name, job in examples.items():
            assert job != cases(3 - seed)[name]
            tag, limit, initial, writes = job
            assert tag == "quota" and limit == 381
            assert type(initial) is type(writes) is tuple
            assert len(repr(job)) < 1 << 20
            assert all(type(v) is int and 0 <= v <= 255 for v in initial)
            for i, x in writes:
                assert type(i) is type(x) is int and 0 <= i < len(initial) and 0 <= x <= 255
            result = verify(job)
            print(seed, name, len(initial), len(writes), len(set(result)), result.count(-1))

    # Empty or partial windows, exact ties, reversals, and changes far
    # beyond the previous winning window.
    for a in ((), (255,), (255, 255), (127, 127, 127), (255, 255, 0, 0, 0, 0)):
        verify(("quota", 381, a, ()))
        verify(("quota", 381, a, tuple((i, x) for i in reversed(range(len(a)))
                                       for x in (255, 127, 128, 0, a[i]))))
    verify(("quota", 381, (255, 255, 0, 0, 0, 0, 0),
            ((6, 255), (5, 255), (1, 0), (0, 0), (5, 0), (2, 255), (1, 255))))
    for a in product((0, 127, 255), repeat=5):
        writes = tuple((i, x) for i in range(5) for v in (0, 127, 128, 255)
                       for x in (v, a[i]))
        verify(("quota", 381, a, writes))
    print("All four implementations matched the complete ordered reference.")


if __name__ == "__main__":
    main(argv[1])
