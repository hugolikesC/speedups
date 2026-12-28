"""Check the print queue with fixed arithmetic and a separate field parser."""

import re

import example
from speedups.accelerator import Accelerator


def _check(payload, expected):
    original = repr(payload)
    assert len(original.encode()) < 2 * 1024 * 1024

    def compare(result):
        assert type(result) is tuple and len(result) == len(payload)
        for reply, (_, docs) in zip(result, payload):
            assert type(reply) is tuple and len(reply) == 2 + len(docs)
            assert type(reply[0]) is int and type(reply[1]) is int
            assert all(type(slip) is bytes for slip in reply[2:])
        assert result == expected
        assert len(repr(result).encode()) < 1024 * 1024

    compare(example.direct(payload))
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"), Accelerator(capacity=0),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        compare(example.integrated(engine, payload))
    assert repr(payload) == original


def _hand():
    a = b"STOCK matte card\r\nJOB J7 proof=v2 signed=v2 copies=101 up=4\r\nFINISH trim"
    a3 = b"JOB J7 proof=v3 signed=v2 copies=101 up=4\n"
    b = b"JOB J12 proof=v3 signed=- copies=993 up=4"
    late = b"JOB J12 proof=v3 signed=v2 copies=993 up=4"
    ok = b"JOB J12 proof=v3 signed=v3 copies=993 up=4"
    same = b"JOB J12 proof=v3 signed=v3 copies=996 up=4"
    new = b"JOB J12 proof=v4 signed=v3 copies=996 up=4"
    other = b"JOB J18 proof=v1 signed=v1 copies=7 up=8"
    frames = ((28, (a, b)), (27, (a, late)), (29, (a, ok)), (28, (a, ok)),
              (0, (a3, ok)), (1, (a3, same)), (20, (a3, new)),
              (0, (other, new)), (28, (a, b)),
              (28, (a + b" and wrap", b)), (28, (b, a)))
    # 101 copies need 26 sheets plus 2 for setup. Both 993 and 996
    # need 249 plus 2. A deficit of 250 takes one pack and 251 takes two.
    first = b"J7 v2 PRINT 28"
    hold = b"J7 v3 HOLD signed=v2"
    run = b"J12 v3 PRINT 251"
    wait = b"J12 v4 HOLD signed=v3"
    expected = ((28, 0, first, b"J12 v3 HOLD signed=-"),
                (28, 1, first, b"J12 v3 HOLD signed=v2"),
                (279, 1, first, run), (279, 2, first, run),
                (251, 2, hold, run), (251, 1, hold, run), (0, 0, hold, wait),
                (3, 1, b"J18 v1 PRINT 3", wait),
                (28, 0, first, b"J12 v3 HOLD signed=-"),
                (28, 0, first, b"J12 v3 HOLD signed=-"),
                (28, 0, b"J12 v3 HOLD signed=-", first))
    _check(frames, expected)


def _reference(loose, docs):
    total = 0
    slips = []
    for doc in docs:
        line, = [s for s in doc.splitlines() if s.startswith(b"JOB ")]
        _, job, *pairs = line.split()
        fields = dict(p.split(b"=") for p in pairs)
        proof = fields[b"proof"]
        signed = fields[b"signed"]
        prefix = job + b" " + proof
        if signed == proof:
            whole, extra = divmod(int(fields[b"copies"]), int(fields[b"up"]))
            sheets = whole + int(extra != 0) + 2
            total += sheets
            slips.append(prefix + b" PRINT " + str(sheets).encode())
        else:
            slips.append(prefix + b" HOLD signed=" + signed)
    whole, extra = divmod(max(0, total - loose), 250)
    return (total, whole + int(extra != 0), *slips)


def main():
    label = example.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", label)
    _hand()
    seen = set()
    for seed in (1, 2):
        data = example.inputs(seed)
        assert type(data) is dict and tuple(data) == ("local", "turnover")
        assert data == example.inputs(seed)
        counts = []
        for payload in data.values():
            assert type(payload) is tuple and 8 <= len(payload) <= 32
            assert payload not in seen
            seen.add(payload)
            size = changes = 0
            previous = None
            for frame in payload:
                assert type(frame) is tuple and len(frame) == 2
                loose, docs = frame
                assert type(loose) is int and 0 <= loose < 250
                assert type(docs) is tuple and docs
                assert all(type(doc) is bytes for doc in docs)
                size += sum(map(len, docs))
                if previous is not None:
                    assert len(previous) == len(docs)
                    changes += sum(a != b for a, b in zip(previous, docs))
                previous = docs
            counts.append(changes)
            assert 40 * 1024 <= size <= 300 * 1024
            _check(payload, tuple(_reference(*frame) for frame in payload))
        assert 0 < counts[0] < counts[1]


if __name__ == "__main__":
    main()
