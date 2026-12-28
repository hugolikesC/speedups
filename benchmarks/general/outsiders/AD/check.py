"""Run python3 -B check.py PATH_TO_TRIAL_PY with the reviewed AD file."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def reference(payload):
    _, data, low, high = payload
    result = bytearray()
    for pos in range(0, len(data), 4):
        record = data[pos:pos + 4]
        result.extend(bytes(4) if low <= record[-1] <= high else record)
    return bytes(result)


def verify(trial, payload):
    operation, data, low, high = payload
    assert type(payload) is tuple and type(operation) is str and operation == "clear"
    assert type(data) is bytes and len(data) % 4 == 0
    assert type(low) is type(high) is int and 0 <= low <= high <= 255
    assert len(repr(payload)) <= 1 << 20
    expected = reference(payload)
    answers = []
    for method in (trial.direct, trial.strong, trial.optimized, special):
        value = method(payload)
        assert type(value) is bytes and value == expected, (method.__name__, payload)
        answers.append(value)
    return answers, expected


def channels(data):
    histories = {}
    for pos in range(0, len(data), 4):
        tag = data[pos + 3]
        histories.setdefault(tag, bytearray()).extend(data[pos:pos + 3])
    return histories


def tagged(tags, low, high):
    raw = bytearray()
    for i, tag in enumerate(tags):
        raw.extend((i % 256, 255 - i % 256, tag, tag))
    return "clear", bytes(raw), low, high


def edges():
    # Every short selection mask, including empty, all, neither and both edges.
    for size in range(9):
        for tags in product((0, 255), repeat=size):
            yield tagged(tags, 255, 255)
    for lo, hi in ((0, 0), (0, 255), (17, 34), (254, 255)):
        yield tagged(range(256), lo, hi)
    yield "clear", b"\x01\x00\xff\x08" * 128, 7, 9
    for block in (b"\x01\x00", b"\x00\x00\x01", b"\x00\x01\x01\x00",
                  b"\x01\x01\x01\x00\x00", b"\x00\x01\x00\x01\x01"):
        for copies in (2, 8, 35):
            tags = block * copies + block[:-1]
            yield tagged(tags, 1, 1)
            # A change in the final full group can invalidate the inferred pitch.
            i = len(block) * copies - 1
            yield tagged(tags[:i] + bytes((1 - tags[i],)) + tags[i + 1:], 1, 1)


def main(path):
    spec = spec_from_file_location("ad_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    names = label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        a, b = jobs.values()
        assert a[2:] == b[2:] and a[1] != b[1] and channels(a[1]) == channels(b[1])
        for name, job in jobs.items():
            if previous is not None:
                assert job != previous[name]
            saved.append(verify(trial, job))
            _, data, lo, hi = job
            flags = bytes(lo <= tag <= hi for tag in data[3::4])
            runs = flags[0] + flags.count(b"\x00\x01")
            print(seed, name, "records", len(flags), "selected", sum(flags), "runs", runs)
        previous = jobs
    count = 0
    for payload in edges():
        verify(trial, payload)
        count += 1
    for answers, expected in saved:
        assert all(answer == expected for answer in answers)
    print("Edge cases passed", count)
    print("Exact output types, byte order, paired channel histories and saved results passed.")


if __name__ == "__main__":
    main(sys.argv[1])
