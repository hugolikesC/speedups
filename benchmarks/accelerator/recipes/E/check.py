"""Independent arithmetic, ticket ordering and public API checks."""

import re

import example
from speedups.accelerator import Accelerator


def _plain(x):
    if type(x) is tuple:
        for child in x:
            _plain(child)
    else:
        assert x is None or (type(x) is int and 0 <= x <= 10**18)


def _reference(payload):
    (proofs, jobs, limit), frames = payload
    assert 8 <= len(frames) <= 32
    catalog, orders = list(proofs), list(jobs)
    replies = []
    for proof_edits, job_edits, queue in frames:
        for records, edits in ((catalog, proof_edits), (orders, job_edits)):
            assert len(dict(edits)) == len(edits)
            for i, row in edits:
                assert 0 <= i < len(records)
                records[i] = row
        assert 1 <= limit <= len(queue) == len(set(queue))
        for version, signed, pages in catalog:
            assert version > 0 and pages > 0
            assert signed is None or 1 <= signed <= version
        for body, cover, copies in orders:
            assert 0 <= body < len(catalog) and 0 <= cover < len(catalog) and copies > 0

        candidates = []
        for pos, job in enumerate(queue):
            assert 0 <= job < len(orders)
            body, cover, copies = orders[job]
            parts = catalog[body], catalog[cover]
            if any(version != approval for version, approval, _ in parts):
                continue
            sheets = copies * sum(-(-pages // 4) for _, _, pages in parts)
            assert 0 < sheets <= 10**18
            trays = -(-sheets // 250)
            minutes = -(-sheets // 30) + (trays - 1) + 3
            blocks = -(-minutes // 5)
            candidates.append((-blocks, pos, (job, sheets, blocks)))
        replies.append(tuple(ticket for _, _, ticket in sorted(candidates)[:limit]))
    return tuple(replies)


def _check(payload, hand=None):
    _plain(payload)
    before = repr(payload)
    assert len(before.encode()) < 2**21
    expected = _reference(payload)
    if hand is not None:
        assert expected == hand
    direct = example.direct(payload)
    _plain(direct)
    assert direct == expected and len(repr(direct).encode()) < 2**20
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        actual = example.integrated(engine, payload)
        _plain(actual)
        assert actual == direct and repr(payload) == before
    return sum(len(queue) for _, _, queue in payload[1])


def _hand():
    proofs = ((2, 2, 5), (1, 1, 4), (3, 2, 12), (1, 1, 8), (4, 4, 4))
    jobs = ((0, 1, 20), (3, 4, 30), (2, 1, 90), (0, 4, 20))
    q, reordered = (3, 0, 1, 2), (0, 3, 2, 1)
    frames = (
        ((), (), q),
        # The sheet vector stays equal, but the first tied job changes.
        ((), (), (0, 3, 1, 2)),
        (((2, (3, 3, 12)),), (), q),
        (((1, (2, 1, 4)),), (), q),
        ((), ((2, (2, 4, 90)),), q),
        (((4, (5, None, 4)),), (), q),
        (((1, (2, 2, 4)),), (), q),
        (((4, (5, 5, 4)),), ((2, (2, 4, 15)),), reordered),
        # Changing the body of job 1 leaves its count unchanged until the next edit.
        ((), ((1, (0, 4, 30)),), reordered),
        (((0, (3, 2, 5)),), (), reordered),
        (((0, (3, 3, 5)),), ((3, (0, 4, 100)),), reordered),
    )
    # 360 sheets need 12 printing minutes, one reload and three setup minutes.
    expected = (
        ((1, 90, 2), (3, 60, 1)),
        ((1, 90, 2), (0, 60, 1)),
        ((2, 360, 4), (1, 90, 2)),
        ((1, 90, 2), (3, 60, 1)),
        ((2, 360, 4), (1, 90, 2)),
        (),
        ((0, 60, 1),),
        ((1, 90, 2), (0, 60, 1)),
        ((1, 90, 2), (0, 60, 1)),
        ((2, 60, 1),),
        ((3, 300, 3), (1, 90, 2)),
    )
    _check(((proofs, jobs, 2), frames), expected)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    title = example.label()
    assert type(title) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", title)
    _hand()
    first = example.inputs(1)
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            if seed == 2:
                assert payload[1] != first[name][1]
            total = _check(payload)
            assert 500 <= total <= 5000
            print(f"seed {seed} {name}   {total} queue positions checked in all modes")
    assert example.inputs(1) == first and example.label() == title
    print("All checks passed")


if __name__ == "__main__":
    main()
