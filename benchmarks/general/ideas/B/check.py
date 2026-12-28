"""Independent small cases and audits. Run with python3 -B check.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import chain, product, zip_longest
from pathlib import Path
from weakref import ref

spec = spec_from_file_location("subject", Path(__file__).with_name("experiment.py"))
subject = module_from_spec(spec)
spec.loader.exec_module(subject)


def check_streams(streams, end=3):
    """A job's entire output encodes its own ordered stream including repeats."""
    def job(keys):
        def consume(key, value, state):
            i = len(state)
            assert key == keys[i]
            return keys[i + 1] if i + 1 < len(keys) else end, state + (value,)
        return keys[0] if keys else end, end, (), consume

    calls = []

    def load(key):
        calls.append(key)
        return None if key == 1 else (key, -key)

    plans = tuple(map(job, streams))
    expected = tuple(tuple(map(load, s)) for s in streams)
    original = calls.copy()
    calls.clear()
    assert subject.together(load, plans, share=False) == expected
    assert calls == original
    calls.clear()
    assert subject.together(load, plans) == expected
    assert set(calls) == set(original) and len(calls) <= len(original)
    if not 2 <= len(plans) <= 4 or sum(map(bool, streams)) < 2:
        assert calls == original
    elif all(tuple(sorted(s)) == s for s in streams):
        assert calls == sorted(set(original))


def exhaustive():
    batches = 0
    for m, base, length in ((2, 3, 3), (3, 2, 2), (4, 2, 1)):
        words = tuple(chain.from_iterable(product(range(base), repeat=n)
                                          for n in range(length + 1)))
        for streams in product(words, repeat=m):
            check_streams(streams)
            batches += 1
    for streams in ((), ((1, 1),), ((0, 1, 2),) * 5):
        check_streams(streams)
        batches += 1
    high = (1 << 63) - 1
    check_streams(((high - 2, high - 1), (high - 1,) * 3, (), (0, high - 1)), high)
    return batches + 1


def backward_decline():
    """A backwards jump can create genuine reuse outside the initial bounds."""
    calls = []

    def load(key):
        calls.append(key)
        return key * key

    jobs = ((0, 3, 0, lambda k, v, s: (k + 1, s + v)),
            (4, 5, 0, lambda k, v, s: (2 if k == 4 else 5, s + v)))
    assert subject.together(load, jobs) == (5, 20)
    assert calls == [0, 1, 2, 4, 2]


def audit_tests(loader, jobs):
    """Test-only key wrappers observe each comparison in the real scheduler."""
    count = 0

    class Key:
        def __init__(self, n):
            self.n = n

        def __eq__(self, other):
            nonlocal count
            count += 1
            return self.n == other.n

        def __lt__(self, other):
            nonlocal count
            count += 1
            return self.n < other.n

    def wrap(first, stop, seed, visit):
        def step(key, item, state):
            nxt, new = visit(key.n, item, state)
            return Key(nxt), new
        return Key(first), Key(stop), seed, step

    old = subject._END
    try:
        subject._END = Key(old)
        answer = subject.together(lambda k: loader(k.n)[0], tuple(wrap(*j) for j in jobs))
    finally:
        subject._END = old
    return answer, count


def applications():
    n = 0
    for name, (loader, jobs, _) in subject.cases():
        expected, traces, direct = subject.evaluate(loader, jobs, "direct")
        serial = list(chain.from_iterable(traces))
        assert direct[0] == len(serial)
        answer, paths, stats = subject.evaluate(loader, jobs, "together")
        assert (answer, paths) == (expected, traces), name
        assert audit_tests(loader, jobs) == (answer, stats[3]), name
        if name == "opposite":
            assert stats[0] == 31 and len(set(serial)) == 16
        else:
            assert stats[:2] == (len(set(serial)), sum(loader(k)[1] for k in set(serial)))
        turns = [k for row in zip_longest(*traces) for k in row if k is not None]
        for method, limit in (("lru1", 1), ("lru8", 8), ("round8", 8), ("full", len(serial))):
            answer, paths, stats = subject.evaluate(loader, jobs, method)
            assert (answer, paths) == (expected, traces), (name, method)
            resident = []
            misses = []
            for k in turns if method == "round8" else serial:
                if k in resident:
                    resident.remove(k)
                else:
                    misses.append(k)
                    if len(resident) == limit:
                        resident.pop(0)
                resident.append(k)
            assert stats[:2] == (len(misses), sum(loader(k)[1] for k in misses))
            assert stats[4:] == (len(serial), len(misses) - len(resident), len(resident))
        n += 1
    return n


def retention():
    """No prior object should be live at the start of the next load."""
    from gc import collect

    class Payload:
        pass

    previous = None

    def load(_):
        nonlocal previous
        if previous is not None and previous() is not None:
            collect()
            assert previous() is None
        result = Payload()
        previous = ref(result)
        return result

    plans = tuple((i, 40, 0, lambda k, x, n: (k + 1, n + 1)) for i in range(4))
    assert subject.together(load, plans) == (40, 39, 38, 37)
    collect()
    assert previous is not None and previous() is None


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run checks with assertions enabled")
    print("Stream batches checked", exhaustive())
    backward_decline()
    print("Backwards overlap after a decline checked")
    print("Application and control cases audited", applications())
    retention()
    print("Payload retention check passed")
