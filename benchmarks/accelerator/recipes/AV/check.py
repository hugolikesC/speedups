"""Check exhibit selection, field updates and complete print plans."""

import re

import example
from speedups.accelerator import Accelerator


def plain(value):
    if type(value) is tuple:
        return all(plain(item) for item in value)
    return type(value) in (bytes, str, int, bool) or value is None


def same(left, right):
    if type(left) is not type(right):
        return False
    if type(right) is tuple:
        return len(left) == len(right) and all(same(a, b) for a, b in zip(left, right))
    return left == right


def independent(payload):
    # Count each catalogue name in a whitespace-separated list of maximal
    # runs. A run beginning with a digit cannot equal a valid name.
    alphabet = b"0123456789_ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    table = bytes(i if i in alphabet else 32 for i in range(256))
    (k, catalogue), frames = payload
    settings = {}
    for code, count, space, wide, small in catalogue:
        settings[code + "_cm"] = space
        settings[code + "_wide"] = wide
        settings[code + "_small"] = small
    replies = []
    for document, edits in frames:
        for name, value in edits:
            settings[name] = value
        runs = document.translate(table).split()
        order = sorted((-runs.count(row[0].encode("ascii")), i)
                       for i, row in enumerate(catalogue))
        reply = []
        for _, i in order[:k]:
            code, count = catalogue[i][:2]
            per_card = settings[code + "_cm"] // count
            for size, width in (("wide", 28), ("small", 14)):
                if per_card >= width:
                    needed = count - settings[code + "_" + size]
                    sheets = -(-(width * needed) // 56)
                    plan = (size, width * count, needed, sheets)
                    break
            else:
                plan = ("guide", 0, 0, 0)
            reply.append((code, plan))
        replies.append(tuple(reply))
    return tuple(replies)


def verify(payload, expected=None):
    assert type(payload) is tuple and plain(payload)
    original = repr(payload).encode("ascii")
    assert len(original) < 2 * 1024**2
    (k, catalogue), frames = payload
    assert type(k) is int and 1 <= k <= len(catalogue)
    assert 8 <= len(frames) <= 32
    assert len({row[0] for row in catalogue}) == len(catalogue)
    bounds = {}
    for code, count, space, wide, small in catalogue:
        assert type(code) is str and re.fullmatch("[a-zA-Z_][a-zA-Z_0-9]*", code)
        assert all(type(x) is int for x in (count, space, wide, small))
        assert count > 0 and space >= 0 and 0 <= wide <= count and 0 <= small <= count
        bounds[code + "_cm"] = None
        bounds[code + "_wide"] = bounds[code + "_small"] = count
    for doc, edits in frames:
        assert type(doc) is bytes and type(edits) is tuple
        assert len(dict(edits)) == len(edits)
        for field, replacement in edits:
            assert type(replacement) is int and replacement >= 0
            assert bounds[field] is None or replacement <= bounds[field]

    fresh = independent(payload)
    if expected is not None:
        assert same(expected, fresh)
    direct = example.direct(payload)
    assert same(direct, fresh) and plain(direct)
    assert len(direct) == len(frames) and len(repr(direct).encode("ascii")) < 1024**2
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", verify=True),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        assert same(result, fresh)
        assert repr(payload).encode("ascii") == original
    return direct


def hand():
    catalogue = (("Rose", 3, 84, 0, 1), ("Ash_2", 2, 28, 1, 0),
                 ("Oak", 1, 9, 0, 0), ("Cove", 3, 84, 0, 1))
    guide = b"Rose Ash_2 Ash_2 9Rose Oak new new"
    frames = (
        (guide, ()),
        (guide, (("Ash_2_cm", 56), ("Rose_small", 3))),
        (b"Oak Oak Rose Cove 9Ash_2", (("Rose_cm", 42), ("Ash_2_small", 2))),
        (b"Oak\xffCove Cove Oak Oak", (("Oak_cm", 14), ("Rose_wide", 2))),
        (b"Cove Rose 2Ash_2", ()),
        (b"", (("Rose_cm", 84), ("Ash_2_cm", 28))),
        (b"Rose Cove cove ROSE _Rose 2Oak", (("Cove_wide", 2),)),
        (b"Rose_Cove Oak_Oak Ash_2", (("Rose_cm", 41), ("Ash_2_cm", 27))),
    )
    absent = ("guide", 0, 0, 0)
    expected = (
        (("Ash_2", ("small", 28, 2, 1)), ("Rose", ("wide", 84, 3, 2))),
        (("Ash_2", ("wide", 56, 1, 1)), ("Rose", ("wide", 84, 3, 2))),
        (("Oak", absent), ("Rose", ("small", 42, 0, 0))),
        (("Oak", ("small", 14, 1, 1)), ("Cove", ("wide", 84, 3, 2))),
        (("Rose", ("small", 42, 0, 0)), ("Cove", ("wide", 84, 3, 2))),
        (("Rose", ("wide", 84, 1, 1)), ("Ash_2", ("small", 28, 0, 0))),
        (("Rose", ("wide", 84, 1, 1)), ("Cove", ("wide", 84, 1, 1))),
        (("Ash_2", absent), ("Rose", absent)),
    )
    verify(((2, catalogue), frames), expected)


def main():
    label = example.label()
    assert type(label) is str and re.fullmatch("[A-Za-z0-9 -]{1,70}", label)
    hand()
    previous = {}
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert same(tuple(jobs.items()), tuple(example.inputs(seed).items()))
        assert jobs["local"] != jobs["turnover"]
        for name, payload in jobs.items():
            assert payload != previous.get(name)
            previous[name] = payload
            replies = verify(payload)
            selections = [tuple(code for code, plan in row) for row in replies]
            assert len(set(selections)) > 1
            size = sum(len(doc) for doc, edits in payload[1])
            assert 40 * 1024 <= size <= 300 * 1024
            print(seed, name, len(replies), "drafts", size, "document bytes",
                  len(set(selections)), "distinct selection orders")


if __name__ == "__main__":
    main()
