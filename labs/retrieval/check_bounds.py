"""Focused floating-point and tie-breaking tests. Run python3 -B check_bounds.py."""

import json
import math
from collections import Counter

if __package__:
    from .oracle import BruteBM25
    from .sparse import SparseBM25
else:
    from oracle import BruteBM25
    from sparse import SparseBM25


def _boundary():
    """Make two common terms together tie or just beat/lose to a rare term.

    With b=0, a singleton has impact equal to its IDF. Solve for k1 at
    the tie, then select adjacent binary64 output scores on this platform.
    """
    rare = math.log1p(90.5 / 10.5)
    common = math.log1p(10.5 / 90.5)
    target = rare / (2 * common)
    for count in (16, 32, 64):
        centre = count * (target - 1.0) / (count - target)
        values = {}
        for i in range(-16, 17):
            k1 = centre + i * math.ulp(centre)
            pair = 2 * (common * (count * (k1 + 1.0) / (count + k1)))
            values[pair] = k1
        cuts = (math.nextafter(rare, 0.0), rare, math.nextafter(rare, math.inf))
        if all(x in values for x in cuts):
            return count, [values[x] for x in cuts]
    raise AssertionError("no neighboring binary64 cut points found")


def run() -> dict[str, int]:
    if not __debug__:
        raise RuntimeError("run these checks without -O or PYTHONOPTIMIZE")
    plans = Counter()

    def check(docs, queries, ks, *, k1=1.2, b=0.75, **settings):
        oracle = BruteBM25(docs, k1=k1, b=b)
        sparse = SparseBM25(docs, k1=k1, b=b, **settings)
        for query in queries:
            ordered = oracle.search(query, len(docs))
            for k in ks:
                expected = ordered[:k]
                hits, stats = sparse.explain(query, k)
                assert hits == expected, (stats, query, k, settings)
                assert sparse.search(query, k) == expected
                assert sparse.search_unpruned(query, k) == expected
                plans[stats.plan] += 1
        return oracle

    # Equal winners in all rows. The mixed block can be visited first
    # because its two maxima occur in different rows. Earlier IDs must win.
    for start in (4, 12, 16):
        docs = ["a a b"] * 21
        docs[start : start + 4] = ["a b b", "a a b"] * 2
        baseline = check(docs, ["b A b"], (1, 3, 5, 21), b=0, block_size=4)
        assert [i for i, _ in baseline.search("a b")] == list(range(5))

    # A one-ULP advantage must outweigh the smallest possible document ID.
    docs = ["a b"] * 23 + ["a a b b"]
    baseline = check(docs, ["b a"], (1, 2), k1=math.ulp(1.0), b=0, block_size=4)
    (i, high), (j, low) = baseline.search("a b", 2)
    assert (i, j) == (23, 0) and high == math.nextafter(low, math.inf)

    # The three term impacts are a permutation. Changing accumulation
    # order can change the final low bit, even for the same bag of terms.
    docs = (["a b c c c", "a b b b c", "a a a b c"] * 11)[:32]
    check(docs, ["c b a", "a b c a"], (1, 5, 17), b=0, block_size=4)

    count, params = _boundary()
    docs = ["x y " * count] * 90 + ["z"] * 10
    for shift, k1 in zip((-1, 0, 1), params):
        baseline = check(docs, ["y z x"], (1, 3, 10), k1=k1, b=0, block_size=4)
        expected = 90 if shift < 0 else 0
        assert baseline.search("y z x", 1)[0][0] == expected

    docs = ["base tag", "base base tag"] + ["base"] * 83 + ["tag"]
    check(docs, ["tag base", "tag", "base", "nothing"], (0, 1, 2, 5, 19, 87))
    docs = ["Σς Straße", "σσ STRASSE", "é", "e\u0301", "K", "k", "İ", "i", ""]
    check(docs, ["ΣΣ straße", "É", "E\u0301", "K", "İ", ""], (1, 2, 7, 10))

    # Large, nonaligned corpora expose packed lane boundaries. A rare
    # contribution on the final row must survive any dense-term filter.
    docs = ["a b", "a c", "b c", "c d"] * 254 + ["a b c"] * 8 + ["rare"]
    for packed in (True, False):
        check(docs, ["a b c", "rare a c b", "c b", "rare"], (1, 5, 17),
              b=0, head_size=0, packed=packed)
    # Tiny differences can disappear after fixed-point rounding. Retain all
    # close candidates until the binary64 ranking can separate them.
    docs = ["a b", "a c", "b c", "d"] * 254 + ["a b c"] * 8 + ["a a b b c c"]
    check(docs, ["a b c"], (1, 5), k1=math.ulp(1.0), b=0)

    # The exact winner deliberately trails 13 other documents by five
    # units of the integer score. A threshold without rounding slack fails.
    terms = "a b c d e f g "
    docs = [terms] * 1011 + ["a " + "b c d e f g " * 4] * 13 + [terms * 3]
    q = math.log1p(0.5 / 1025.5) * 2**22
    k1 = math.sqrt(2.0) * (2.0 - q % 1.0) / q
    q1, q3, q4 = (int(q * (t * (k1 + 1.0) / (t + k1))) for t in (1, 3, 4))
    assert q1 + 6 * q4 - 7 * q3 == 5
    baseline = check(docs, [terms], (1, 5), k1=k1, b=0)
    assert baseline.search(terms, 1)[0][0] == 1024

    # Large term counts can exceed a lane limit singly or in combination.
    for count in (420, 1024):
        docs = [""] * 513 + ["x y"] * 511 + ["x y " * count]
        check(docs, ["x y"], (1, 5, 515), k1=1e6, b=0)
    return {"rankings": sum(plans.values()), **dict(sorted(plans.items()))}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
