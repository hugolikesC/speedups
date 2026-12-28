"""Run with the path to the reviewed trial.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def reference(job):
    _, (origin, scale), points = job
    answer = bytearray()
    for point in points:
        x = (point - origin) * scale
        answer.append(x & 255)
        answer.append((x >> 8) & 255)
    return bytes(answer)


def compare(trial, job):
    expected = reference(job)
    for method in (trial.direct, trial.strong, trial.optimized, special):
        actual = method(job)
        assert type(actual) is bytes and actual == expected, (method.__name__, job)
    return expected


def main(path):
    spec = spec_from_file_location("reviewed", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    descriptions = label()
    assert type(descriptions) is tuple and len(descriptions) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80
               for s in descriptions)

    previous = None
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            assert type(payload) is tuple and len(payload) == 3
            kind, settings, points = payload
            assert kind == "sensor" and type(settings) is tuple
            assert all(type(x) is int for x in settings)
            assert 0 <= settings[0] <= 255 and 1 <= settings[1] <= 128
            assert type(points) is bytes and points and len(points) % 2 == 0
            for a, b in zip(points[::2], points[1::2]):
                assert 0 <= a < b <= 144
                if name == "adverse":
                    assert a % 6 == 0 and b - a == 6 and 12 <= a < b <= 108
            if previous is not None:
                assert points != previous[name][2]
            expected = compare(trial, payload)
            assert max(len(repr(payload)), len(repr(expected))) < 2**20
            saved.append((special(payload), expected))
            print(seed, name, len(points) // 2, "bookings,", len(expected), "bytes")
        previous = jobs

    example = ("sensor", (12, 5), bytes((6, 18, 18, 24)))
    assert compare(trial, example) == b"\xe2\xff\x1e\x00\x1e\x00\x3c\x00"
    codes = bytes(range(256))
    for settings in ((0, 1), (0, 128), (255, 128), (129, 17), (127, 1)):
        for points in (b"", b"\xff", codes[:-1], codes, codes + b"\x00",
                       codes[::-1] * 2, b"\x80" * 301):
            compare(trial, ("sensor", settings, points))
    for answer, expected in saved:
        assert answer == expected
    print("Complete ordered byte strings and types matched.")


if __name__ == "__main__":
    main(sys.argv[1])
