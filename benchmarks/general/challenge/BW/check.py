"""Run python3 -B check.py PATH_TO_TRIAL_PY for the reviewed trial."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def verify(trial, payload):
    expected = trial.direct(payload)
    assert type(expected) is tuple and len(expected) == len(payload[2])
    assert all(type(v) is bool for v in expected)
    for solve in (competitor, trial.strong, trial.optimized):
        got = solve(payload)
        assert type(got) is tuple and all(type(v) is bool for v in got)
        assert got == expected
    return competitor(payload), expected


def corners():
    for kind, value in (("marks", 0), ("stations", 0), ("codes", b"|A|")):
        yield kind, (), ((7, value),)
        yield kind, (), ()
    yield "codes", (b"A", b"BC", b"\xff"), tuple(
        (64 * (i % 3), x) for i, x in enumerate(
            (b"|A|", b"|AA|A1|", b"|ABC|", b"|BC|", b"||", b"|\xff|", b"|A||BC|")))
    hi = 1 << 255
    yield "stations", (0, hi | 3, 12, 12), tuple(
        (64 * i, x) for i, x in enumerate((0, 3, 5, 4, hi, hi | 4, 15, 0)))
    # Second reference shares five occupied bytes. Damage each of its other
    # three positions so the only successful search is the spill scan.
    p = 255 << 56
    hidden = p ^ (1 << 40) ^ (1 << 48) ^ (1 << 56)
    yield "marks", (0, p), ((0, hidden), (64, 0), (0, hidden ^ 1), (0, hidden ^ 3))
    # Four changed byte positions and a fifth deciding position.
    yield "marks", ((1 << 64) - 1, 0), ((0, 0x01010101), (0, 0x0101010101))
    # The initial switching window closes before the first change.
    marks = tuple(i * 0x0101010101010101 for i in range(64))
    yield "marks", marks, ((0, 0),) * 64 + ((0, marks[62]), (0, marks[63])) * 32


def random_jobs(rng):
    for size in (1, 48, 64, 91):
        for kind in ("marks", "stations", "codes"):
            if kind == "codes":
                rules = tuple(str(i).encode("ascii") for i in range(14))
            else:
                bits = 256 if kind == "stations" else 64
                rules = tuple(rng.getrandbits(bits) for _ in range(33))
            events = []
            for i in range(size):
                source = 1 + 64 * rng.randrange(12)
                r = rng.choice(rules)
                if kind == "codes":
                    value = b"|x|" + (b"9" if i % 3 else b"") + r + b"|z|"
                elif kind == "stations":
                    value = r & rng.getrandbits(256) if i % 3 else rng.getrandbits(256)
                else:
                    value = r
                    for bit in rng.sample(range(64), i % 7):
                        value ^= 1 << bit
                events.append((source, value))
            yield kind, rules, tuple(events)


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = [verify(trial, payload) for payload in corners()]
    total = 0
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for payload in cases.values():
            total += len(payload[2])
            saved.append(verify(trial, payload))
        saved.extend(verify(trial, job) for job in random_jobs(Random(seed)))
    assert all(got == expected for got, expected in saved)
    print("PASS", len(saved), "jobs including", total, "events in generated cases")


if __name__ == "__main__":
    main(argv[1])
