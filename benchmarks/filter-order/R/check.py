"""Check the generated texts against direct parsers and all six fixed orders."""
from itertools import permutations, product
from random import Random, getstate
import re
from statistics import median
from time import perf_counter_ns

if __package__:
    from .cases import cases
else:
    from cases import cases


SEED = 29
ORDERS = tuple(permutations(range(3)))
PUNCTUATION = str.maketrans({c: " " for c in ".,!?"})


def reference(name, row):
    """Independent checks for the grammar of the generated text."""
    if name == "r-pages":
        section, language, stage, file = row.split("/")
        return section == "guides", stage == "live", file.rsplit(".", 1)[1] in {"md", "mdx"}
    if name == "r-returns":
        subject = row["subject"].split()[0] in {"Return", "Refund"}
        words = row["body"].translate(PUNCTUATION).split()
        mentions = any(w.lower() in {"return", "refund", "exchange"} for w in words)
        code = False
        for word in words:
            prefix, _, digits = word.partition("-")
            if prefix in {"SO", "WEB"} and len(digits) == 6 and digits.isascii() and digits.isdigit():
                code = True
        return subject, mentions, code
    assert name == "r-notices"
    title, body = row
    spellings = {"coffee", "café", "CAFE\u0301", "ＣＡＦÉ"}
    mentions = any(w in spellings for w in body.translate(PUNCTUATION).split())
    return mentions, body.count(" ") + 1 >= 36, title.split()[0] in {"Saturday", "Sunday"}


def inspect_batch(batch):
    assert type(batch) is list and len(batch) == 3
    assert {entry[0] for entry in batch} == {"r-pages", "r-returns", "r-notices"}
    answers = []
    for entry in batch:
        assert type(entry) is tuple and len(entry) == 3
        name, predicates, rows = entry
        assert re.fullmatch(r"r-[a-z0-9]+(?:-[a-z0-9]+)*", name)
        assert type(predicates) is tuple and len(predicates) == 3
        assert type(rows) is list and rows and len({id(x) for x in rows}) == len(rows)
        truth = [tuple(fn(x) for fn in predicates) for x in rows]
        assert all(type(flag) is bool for flags in truth for flag in flags)
        assert truth == [reference(name, x) for x in rows]
        assert set(truth) == set(product((False, True), repeat=3))
        kept = [i for i, flags in enumerate(truth) if all(flags)]
        answers.append(kept)
        print(name, "rows", len(rows), "matches", len(kept))
        if name == "r-returns":
            a, b, c = map(sum, zip(*truth))
            ab = sum(x and y for x, y, _ in truth)
            ac = sum(x and z for x, _, z in truth)
            assert a < b < c and ab > ac
            print("  passes A B C AB AC", a, b, c, ab, ac)
            print("  calls ABC ACB", len(rows) + a + ab, len(rows) + a + ac)
    return answers


def direct(predicates, rows, order):
    p, q, r = (predicates[i] for i in order)
    return [x for x in rows if p(x) and q(x) and r(x)]


def main():
    if not __debug__:
        raise RuntimeError("Run the checks without -O")
    state = getstate()
    baseline = cases(SEED)
    answers = inspect_batch(baseline)
    other = cases(SEED + 1)
    assert all(x[2] != y[2] for x, y in zip(baseline, other))
    del other
    clock = perf_counter_ns
    rng = Random(415)
    builds = []
    totals = {order: [] for order in ORDERS}
    for _ in range(5):
        start = clock()
        batch = cases(SEED)
        builds.append(clock() - start)
        assert batch == baseline
        for (_, _, rows), (_, _, saved) in zip(batch, baseline):
            assert rows is not saved and all(x is not y for x, y in zip(rows, saved))
        for order in rng.sample(ORDERS, len(ORDERS)):
            start = clock()
            outputs = [direct(fns, rows, order) for _, fns, rows in batch]
            totals[order].append(clock() - start)
            for (_, _, rows), expected, actual in zip(batch, answers, outputs):
                assert len(actual) == len(expected)
                assert all(x is rows[i] for x, i in zip(actual, expected))
            del outputs
        assert batch == baseline
        del batch
    assert state == getstate()
    print(f"seed {SEED}, median generation {median(builds) / 1e6:.3f} ms")
    for order in ORDERS:
        label = "".join("ABC"[i] for i in order)
        print(f"{label} median of five three-batch totals {median(totals[order]) / 1e6:.3f} ms")


if __name__ == "__main__":
    main()
