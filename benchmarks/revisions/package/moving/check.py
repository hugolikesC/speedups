"""Pass the reviewed validate.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from workload import cases, merge, reference, scan


def exact(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for x, y in zip(got, expected):
            exact(x, y)
    else:
        assert type(got) is int and got.bit_length() <= 128 and got == expected


def splits(data, cuts):
    expected = reference(data)
    exact(scan(data), expected)
    for i in cuts:
        a = scan(data[:i])
        exact(merge(a, scan(data[i:])), expected)
        for j in cuts:
            if j >= i:
                b, c = scan(data[i:j]), scan(data[j:])
                exact(merge(merge(a, b), c), expected)
                exact(merge(a, merge(b, c)), expected)


def check_motion(docs):
    forward = back = same = retouched = 0
    for old, new in zip(docs, docs[1:]):
        if old == new:
            same += 1
            continue
        pos = len(old) // 4
        located = new.find(old[pos:pos + 256])
        assert located >= 0
        shift = located - pos
        assert shift * (len(new) - len(old) - shift) < 0
        forward += shift < 0
        back += shift > 0
        lo, hi = max(0, -shift), min(len(old), len(new) - shift)
        a, b = old[lo:hi], new[lo + shift:hi + shift]
        assert len(a) * 10 > 9 * max(len(old), len(new))
        if a != b:
            assert a[:8000] == b[:8000] and a[-8000:] == b[-8000:]
            retouched += 1
    assert (forward, back, same, retouched) == (36, 6, 6, 3)


def main(path):
    spec = spec_from_file_location("revision_validator", path)
    validator = module_from_spec(spec)
    spec.loader.exec_module(validator)
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert jobs == cases(seed)
        (label, (_, _, docs)), = jobs.items()
        if previous is not None:
            assert label == previous[0] and docs != previous[1]
        previous = label, docs
        total = sum(map(len, docs))
        assert 48 <= len(docs) <= 64 and max(map(len, docs)) <= 131072
        assert 1000000 <= total <= 2500000 and len(set(map(len, docs))) > 1
        check_motion(docs)
        answers = validator.validate(jobs)
        assert len(answers) == len(docs)
        for doc, answer in zip(docs, answers):
            exact(answer, reference(doc))
        print(seed, len(docs), total, min(map(len, docs)), max(map(len, docs)))
        rng = Random(seed)
        binary = bytes(int(256 * rng.random()) for _ in range(1027))
        splits(binary, (0, 1, 7, 31, 63, 129, 512, 1026, 1027))

    exact(scan(b""), (0, (0, 0), (0, 0), (0, 0)))
    exact(scan(b"\x3f\xe4"), (2, (1, 3), (0, -1), (3, 3)))
    exact(scan(b"\xe4\x3f"), (2, (1, 3), (-2, 0), (1, 4)))
    for code in range(256):
        exact(scan(bytes([code])), reference(bytes([code])))
    for data in (b"", b"\x88", b"\x77\x88\xff", b"\x00" * 8,
                 b"\x80\x08\x70\x07\x11", b"\x1f\xf1" * 6):
        splits(data, range(len(data) + 1))
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])
