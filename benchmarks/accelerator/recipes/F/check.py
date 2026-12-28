"""Hand calculation and independent complete-output checks."""

import re

import example
from speedups.accelerator import Accelerator


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def plain_size(value):
    """The example's entire payload and answer domain is tuples of plain ints."""
    def visit(x):
        if type(x) is tuple:
            for item in x:
                visit(item)
        else:
            require(type(x) is int, "expected a plain integer")
    require(type(value) is tuple, "expected a tuple")
    visit(value)
    return len(repr(value).encode("ascii"))


def oracle(payload):
    (proofs, jobs, k), frames = payload
    current = list(proofs)
    answers = []
    cutoff_ties = 0
    for edits in frames:
        for art, version, approved in edits:
            current[art] = (version, approved)
        eligible = []
        for i, (front, back, slot) in enumerate(jobs):
            a, signed_a = current[front]
            b, signed_b = current[back]
            if a == signed_a and b == signed_b:
                eligible.append((slot, i, a, b))
        eligible.sort()
        if len(eligible) > k and eligible[k - 1][0] == eligible[k][0]:
            cutoff_ties += 1
        answers.append(tuple(row[1:] for row in eligible[:k]))
    return tuple(answers), cutoff_ties


def compare(payload, expected):
    before = repr(payload)
    direct = example.direct(payload)
    require(plain_size(direct) < 1024**2 and direct == expected, "direct answer")
    for settings in ({}, {"verify": True}, {"strategy": "direct"},
                     {"strategy": "reuse", "capacity": 3, "verify": True}):
        reply = example.integrated(Accelerator(**settings), payload)
        require(plain_size(reply) < 1024**2 and reply == expected, ("integrated", settings))
    require(repr(payload) == before, "input was modified")


def hand():
    proofs = ((1, 1), (2, 1), (6, 6), (3, 3))
    jobs = ((0, 2, 1), (1, 2, 0), (0, 3, 1), (1, 3, 0), (0, 2, 1), (0, 3, 2))
    frames = (
        (),
        ((1, 2, 2),),
        ((2, 7, 6),),
        ((3, 4, 3),),
        ((2, 7, 7), (1, 3, 2)),
        ((0, 2, 2), (2, 8, 8)),
        ((0, 3, 2), (1, 3, 3)),
        ((3, 4, 4), (2, 8, 8)),
        (),
    )
    expected = (
        ((0, 1, 6), (2, 1, 3)),
        ((1, 2, 6), (3, 2, 3)),
        ((3, 2, 3), (2, 1, 3)),
        (),
        ((0, 1, 7), (4, 1, 7)),
        ((0, 2, 8), (4, 2, 8)),
        ((1, 3, 8),),
        ((1, 3, 8), (3, 3, 4)),
        ((1, 3, 8), (3, 3, 4)),
    )
    payload = ((proofs, jobs, 2), frames)
    require(oracle(payload)[0] == expected, "hand calculation")
    compare(payload, expected)
    # An edited first frame and both extremes of the shortlist size.
    for k in (1, len(jobs)):
        payload = ((proofs, jobs, k), frames[1:])
        compare(payload, oracle(payload)[0])


def check_stream(payload):
    size = plain_size(payload)
    require(size < 2 * 1024**2, "payload size")
    (proofs, jobs, k), frames = payload
    require(8 <= len(frames) <= 32 and 1 <= k <= len(jobs), "frame or k bound")
    require(all(1 <= v < 2**63 and 0 <= a <= v for v, a in proofs), "versions")
    require(all(0 <= f < len(proofs) and 0 <= b < len(proofs) and slot >= 0
                for f, b, slot in jobs), "job fields")
    for edits in frames:
        require(len({art for art, _, _ in edits}) == len(edits), "duplicate edit")
        require(all(0 <= art < len(proofs) and 1 <= v < 2**63 and 0 <= a <= v
                    for art, v, a in edits), "edit fields")
    count = len(proofs) + len(jobs) + sum(map(len, frames))
    require(500 <= count <= 5000, "record count")
    expected, ties = oracle(payload)
    lists = {tuple(i for i, _, _ in reply) for reply in expected}
    require(ties and len(lists) > 1, "ties and changing job IDs")
    compare(payload, expected)
    return count, size, plain_size(expected), ties, len(lists)


def main():
    label = example.label()
    require(type(label) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,70}", label), "label")
    hand()
    distinct = set()
    for seed in (1, 2):
        streams = example.inputs(seed)
        require(type(streams) is dict and tuple(streams) == ("local", "turnover"), "streams")
        require(streams == example.inputs(seed), "deterministic generation")
        for name, payload in streams.items():
            counts = check_stream(payload)
            distinct.add(payload)
            print(seed, name, "records, input bytes, output bytes, tied cutoffs, ID lists", counts)
    require(len(distinct) == 4, "distinct streams")
    print("ok")


if __name__ == "__main__":
    main()
