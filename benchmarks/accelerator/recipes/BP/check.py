"""Check the review list against hand calculations and a line-based reader."""

import example
from speedups.accelerator import Accelerator


def hand_case():
    a = "SQ001-SH010-paint-v01"
    b = "SQ001-SH020-light-v03"
    c = "SQ002-SH030-shadow-v04"
    d = "SQ002-SH040-paint-v02"
    c2 = "SQ002-SH030-shadow-v05"
    la = f"WAIT {a} frames=1001-1031 sample=20s slots=2 due=5m"
    lb = f"WAIT {b} frames=1001-1060 sample=18s slots=2 due=5m"
    lc = f"WAIT {c} frames=1001-1120 sample=30s slots=4 due=5m"
    ld = f"WAIT {d} frames=1001-1060 sample=18s slots=2 due=5m"
    revised = lc.replace(c, c2)
    held = lc.replace("WAIT", "HOLD")
    note = "Check new paint layer\n"
    active = la.replace("WAIT", "RUN")
    first = la + "\n" + lb + "\n"
    second = lc + "\n" + ld
    docs = ((first, "", held, second),
            (note + first, "", held, revised + "\n" + ld),
            (note + active + "\n" + lb, "", held, revised + "\n" + ld),
            (second, second))

    def location(sheet, prefix, line, job):
        return sheet, (len(prefix), len(prefix)+len(line)), job

    # A, B, C, D are 20, 240, 600 and 240 seconds late. Only C reaches
    # band two. In the last frame both occurrences of C must survive.
    expected = (
        (location(3, "", lc, c), location(0, "", la, a), location(0, la+"\n", lb, b)),
        (location(3, "", revised, c2), location(0, note, la, a),
         location(0, note+la+"\n", lb, b)),
        (location(3, "", revised, c2), location(0, note+active+"\n", lb, b),
         location(3, revised+"\n", ld, d)),
        (location(0, "", lc, c), location(1, "", lc, c), location(0, lc+"\n", ld, d)),
    )
    return docs, expected


def read_lines(documents):
    entries = []
    for sheet, text in enumerate(documents):
        offset = 0
        for line in text.splitlines(keepends=True):
            if line.startswith("WAIT "):
                _, job, interval, sample, slots, due = line.split()
                low, high = map(int, interval.split("=")[1].split("-"))
                groups, rest = divmod(high-low+1, int(slots.split("=")[1]))
                cost = (groups + bool(rest)) * int(sample.split("=")[1][:-1])
                available = 60 * int(due.split("=")[1][:-1])
                early = (available - cost) // 300
                span = offset, offset + len(line.rstrip("\n"))
                entries.append((early, sheet, span, job))
            offset += len(line)
    assert len(entries) >= 3
    return tuple(entry[1:] for entry in sorted(entries)[:3])


def exact(actual, wanted):
    assert type(actual) is type(wanted)
    if type(wanted) is tuple:
        assert len(actual) == len(wanted)
        for x, y in zip(actual, wanted):
            exact(x, y)
    else:
        assert type(actual) in (str, int) and actual == wanted, (actual, wanted)


def verify(payload, expected):
    before = repr(payload)
    assert type(payload) is tuple and len(before.encode("utf-8")) < 2**21
    for docs in payload:
        assert type(docs) is tuple and all(type(d) is str for d in docs)
    assert len(repr(expected).encode("utf-8")) < 2**20
    direct = example.direct(payload)
    exact(direct, expected)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        exact(result, expected)
    assert repr(payload) == before
    exact(direct, expected)


def main():
    name = example.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 70
    assert all(c.isalnum() or c in " -" for c in name)
    verify(*hand_case())
    prior = {}
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed) and jobs["local"] != jobs["turnover"]
        for kind, payload in jobs.items():
            assert 8 <= len(payload) <= 32
            size = sum(len(text) for docs in payload for text in docs)
            assert 40 * 1024 <= size <= 300 * 1024
            if kind in prior:
                assert payload != prior[kind]
            prior[kind] = payload
            expected = tuple(read_lines(docs) for docs in payload)
            verify(payload, expected)
            print(seed, kind, len(payload), "revisions,", size, "characters,", len(repr(payload)),
                  "input repr bytes,", len(repr(expected)), "result repr bytes")


if __name__ == "__main__":
    main()
