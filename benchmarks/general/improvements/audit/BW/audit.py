"""Independent Boolean stream checks and a one-entry negative certificate."""

import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    kind, rules, events = payload
    if kind == "codes":
        needles = tuple(b"|" + code + b"|" for code in rules)
        return tuple(any(key in frame for key in needles) for _, frame in events)
    if kind == "stations":
        return tuple(any((need | cap) == cap for cap in rules) for _, need in events)
    return tuple(any(bin(image ^ mark).count("1") <= 4 for mark in rules)
                 for _, image in events)


def certify(rules, events):
    """Store one impossible subset globally, alongside verified source hints."""
    if not rules:
        return (False,) * len(events), {}
    hints = {}
    buckets = {}
    blocked = 0
    limit = None
    out = []
    hits = guards = probes = visits = full = demands = 0
    for source, need in events:
        if blocked:
            guards += 1
            if need & blocked == blocked:
                hits += 1
                out.append(False)
                continue

        probes += 1
        missing = need & ~hints.get(source, rules[0])
        if not missing:
            out.append(True)
            continue
        if limit is None:
            limit = max(map(int.bit_count, rules))
        demands += 1
        if need.bit_count() > limit:
            out.append(False)
            continue
        pivot = 1 << (missing.bit_length() - 1)
        if pivot not in buckets:
            buckets[pivot] = tuple(cap for cap in rules if cap & pivot)
        conflict = pivot
        for cap in buckets[pivot]:
            visits += 1
            if cap & conflict != conflict:
                continue
            full += 1
            missing = need & ~cap
            if not missing:
                hints[source] = cap
                out.append(True)
                break
            # The new bit belongs to need but cannot already be in conflict.
            conflict |= 1 << (missing.bit_length() - 1)
        else:
            blocked = conflict
            out.append(False)

    work = dict(guard_checks=guards, rejections=hits, witness_probes=probes,
                demand_counts=demands, rule_counts=len(rules) if limit is not None else 0,
                bucket_build_tests=len(buckets) * len(rules),
                bucket_visits=visits, full_tests=full)
    return tuple(out), work


def manifests():
    words = (b"", b"A", b"AX", b"XA", b"AB", b"\x00", b"\xff")
    frames = [b"|" + b"|".join(parts) + b"|" for n in (1, 2, 3)
              for parts in product(words, repeat=n)]
    for size in (1023, 1024, 1025, 2051):
        at_end = b"|" + b"x" * (size - 4) + b"|A|"
        frames.extend((at_end, at_end, b"|XA|", b"|A|AB|", at_end,
                       at_end[:-2] + b"AB|", b"||", b"|\xff|\x00|"))
    events = tuple((0 if i % 7 else 64, frame) for i, frame in enumerate(frames))
    for rules in ((b"A", b"AB", b"\xff"), (b"A", b"A"), (b"\x00", b"AX")):
        yield "codes", rules, events


def stations():
    # All subsets of all three-bit capabilities, with both table orders.
    order = (0, 1, 3, 2, 6, 7, 5, 4, 7, 3, 5, 6, 1, 2, 4, 0)
    events = tuple(((0, -3, 64)[i % 3], value) for i, value in enumerate(order))
    for subset in range(256):
        rules = tuple(mask for mask in range(8) if subset & (1 << mask))
        yield "stations", rules, events
        yield "stations", rules[::-1], events
    high, all_bits = 1 << 255, (1 << 256) - 1
    for rules in ((0,), (high,), (0, high, high, 1), (all_bits, 0),
                  (all_bits ^ high, all_bits ^ 1, 0)):
        yield "stations", rules, tuple((0, value) for value in
                                      (0, high, high | 1, all_bits, 1, 0, high))


def marks():
    # Each noise mask flips the high bit of selected bytes. No rule has
    # any of these bits set, so the original anchor is always closest.
    for n in (4, 16, 17, 18, 32, 33):
        rules = tuple(range(n))
        events = []
        for subset in range(256):
            noise = sum(1 << (8 * i + 7) for i in range(8) if subset & (1 << i))
            events.append((subset, (n - 1) | noise))
        events = tuple(events)
        assert reference(("marks", rules, events)) == tuple(i.bit_count() <= 4 for i in range(256))
        yield "marks", rules, events
        yield "marks", rules[::-1] + rules[:2], events
    # All or many residual entries survive. Cross several probe/cooldown cycles.
    events = tuple((0, v) for v in ((1 << 64) - 1,) * 16 +
                   (255, 255 | (3 << 8), 31, 0) * 36)
    yield "marks", tuple(range(32)), events
    yield "marks", (0, 0, 0, 0, 0), events[:7]
    yield "marks", (0,), events


def machine_family(alternate):
    # Bits below 8 are shared accessories. Bits 8 through 14 distinguish
    # optional tooling. Larger bits name the constrained installations.
    a, b, c, d = (1 << bit for bit in (255, 191, 127, 63))
    common = 255
    if alternate:
        rules = (common | b | d,) + tuple(common | a | c | (i << 8)
                                         for i in range(1, 128))
        needs = tuple(((a | b) if i % 2 else (c | d)) | i for i in range(192))
    else:
        rules = (common | b | c,) + tuple(common | a | (b if i % 2 else c) | (i << 8)
                                         for i in range(1, 128))
        needs = tuple(a | b | c | i for i in range(192))
    return "stations", rules, tuple((i % 11, need) for i, need in enumerate(needs))


def count_rejections(job, work, alternate):
    # All answers are false, so the submitted source hint is always rules[0].
    _, rules, events = job
    needs = tuple(need for _, need in events)
    assert len(set(needs)) == len(events)
    assert max(map(int.bit_count, needs)) <= max(map(int.bit_count, rules))
    pivots = tuple(1 << ((n & ~rules[0]).bit_length() - 1) for n in needs)
    assert all(not (rules[0] & p) and all(cap & p for cap in rules[1:])
               for p in set(pivots))
    derived = len(pivots) * (len(rules) - 1)
    assert derived == 24384
    assert work["rejections"] == (0 if alternate else 191)
    assert work["bucket_visits"] == (derived if alternate else 127)
    assert work["full_tests"] == (192 if alternate else 2)
    assert work["bucket_build_tests"] == len(set(pivots)) * len(rules)
    print("alternating" if alternate else "shared triple",
          "derived submitted bucket visits", derived, "certificate work", work)


def typed_equal(actual, expected, name, case):
    if (type(actual) is not tuple or any(type(x) is not bool for x in actual)
            or actual != expected):
        raise AssertionError(("MISMATCH", name, case, expected, actual))


def audit(trial, candidate):
    saved = []
    jobs = answers = 0

    def check(job):
        nonlocal jobs, answers
        expected = reference(job)
        work = None
        for name, method in (("direct", trial.direct), ("improved", candidate.improved)):
            actual = method(job)
            typed_equal(actual, expected, name, jobs)
            saved.append((name, jobs, actual, expected))
        if job[0] == "stations":
            actual, work = certify(job[1], job[2])
            typed_equal(actual, expected, "certificate", jobs)
            saved.append(("certificate", jobs, actual, expected))
        jobs += 1
        answers += len(expected)
        return expected, work

    for family in (manifests, stations, marks):
        for job in family():
            check(job)
    for kind, sample in (("codes", b"|Q|"), ("stations", 0), ("marks", 0)):
        check((kind, (), ((1, sample),)))
        check((kind, (b"Q",) if kind == "codes" else (0,), ()))
    for alternate in (False, True):
        job = machine_family(alternate)
        expected, work = check(job)
        assert not any(expected)
        count_rejections(job, work, alternate)
        if not alternate:
            kind, rules, events = job
            # Drop each constrained capability in turn. Every pair is feasible.
            repaired = tuple((src, need ^ bit) for src, need in events
                             for bit in (0, 1 << 255, 1 << 191, 1 << 127))
            for variant in (rules, rules[::-1]):
                result, _ = check((kind, variant, repaired))
                assert result == (False, True, True, True) * len(events)
            assert all(check((kind, rules + ((1 << 256) - 1,), events))[0])
    for name, case, actual, expected in saved:
        typed_equal(actual, expected, name, case)
    print("PASS", jobs, "jobs", answers, "ordered Booleans per primary method,",
          len(saved), "saved tuples")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original and improved modules in that order")
    audit(load("original", sys.argv[1]), load("candidate", sys.argv[2]))
