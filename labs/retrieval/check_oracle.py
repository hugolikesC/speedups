"""Run with python3 -B check_oracle.py or call run() from another test."""

import json
import math
import re
import sys

if __package__:
    from .data import fixture, natural, workload
    from .oracle import BruteBM25
else:
    from data import fixture, natural, workload
    from oracle import BruteBM25


def _literal(documents, query, k1, b):
    """Compute every score directly from token lists, then sort every row."""
    words = [re.findall(r"\w+", text.casefold()) for text in documents]
    terms = set(re.findall(r"\w+", query.casefold()))
    n = len(words)
    size = sum(len(row) for row in words)
    mean = size / n if size else 1.0
    ordered = sorted((sum(term in row for row in words), term) for term in terms)
    result = []
    for i, row in enumerate(words):
        score = 0.0
        for frequency, term in ordered:
            count = row.count(term)
            if count:
                scale = k1 * (1.0 - b + b * len(row) / mean)
                weight = math.log1p((n - frequency + 0.5) / (frequency + 0.5))
                score += weight * (count * (k1 + 1.0) / (count + scale))
        result.append((i, score))
    return sorted(result, key=lambda pair: (-pair[1], pair[0]))


def _expect_error(expected, operation):
    try:
        operation()
    except expected:
        return
    raise AssertionError(f"expected {expected.__name__}")


def run() -> dict[str, int]:
    if not __debug__:
        raise RuntimeError("run these checks without -O or PYTHONOPTIMIZE")
    documents, queries = fixture()
    cases = [
        ([], ["", "ice"]),
        (["", "---"], ["", "rain"]),
        (["x", "x x x", "", "z"], ["missing", "x", "x X z", "z"]),
        (documents, queries),
    ]
    for n in (0, 1, 7, 41):
        corpus, grouped = workload(n, seed=101, tokens=11, per_group=4)
        assert len(corpus) == n and all(len(q) == 4 for q in grouped.values())
        cases.append((corpus, [q for group in grouped.values() for q in group]))

    notices, searches = natural(34, per_group=4)
    assert (notices, searches) == natural(34, per_group=4)
    assert natural(0)[0] == [] and len(notices) == 34
    assert notices[16] in notices[:16] and notices[33] in notices[:33]
    assert not set.intersection(*(set(re.findall(r"\w+", d.casefold())) for d in notices))
    assert set(searches) == {"subjects", "names", "questions", "unanswerable"}
    assert all(len(group) == 4 for group in searches.values())
    natural_queries = [q for group in searches.values() for q in group]
    cases.append((notices, natural_queries))

    checks = 0
    for corpus, questions in cases:
        for k1, b in ((1.2, 0.75), (0.0, 1.0), (0.25, 0.0), (2.5, 1.0)):
            engine = BruteBM25(iter(corpus), k1=k1, b=b)
            for query in questions:
                truth = _literal(corpus, query, k1, b)
                for k in (0, 1, 2, 3, 5, len(corpus), len(corpus) + 2):
                    assert engine.search(query, k) == truth[:k], (query, k1, b, k)
                    checks += 1

    engine = BruteBM25(documents)
    first, second = engine.search("library", 2)
    assert (first[0], second[0]) == (1, 3) and first[1] == second[1] > 0
    assert engine.search("NOON library noon") == engine.search("library noon")
    assert engine.search("Café", 1)[0][0] == 7
    assert engine.search("Cafe\u0301", 1)[0][0] == 8
    assert engine.search("straße") == engine.search("STRASSE")
    assert engine.search("unknown") == [(i, 0.0) for i in range(5)]
    assert engine.search("north_12", 1)[0][0] == 9
    assert engine.search("north-12", 1)[0][0] == 10
    names = ("rare", "mixed", "common", "missing", "ties")
    assert workload(0, per_group=0) == ([], {name: [] for name in names})

    corpus, groups = workload(128, tokens=24, per_group=8)
    assert (corpus, groups) == workload(128, tokens=24, per_group=8)
    assert (corpus, groups) != workload(128, seed=7, tokens=24, per_group=8)
    assert len({len(text.split()) for text in corpus}) >= 5
    assert set(groups) == {"rare", "mixed", "common", "missing", "ties"}
    engine = BruteBM25(corpus)
    tested_queries = 0
    for name, group in groups.items():
        assert len(group) == len(set(group)) == 8
        for query in group:
            result = engine.search(query, len(corpus))
            positives = [(i, score) for i, score in result if score > 0.0]
            if name == "rare":
                assert 1 <= len(positives) <= 3
            elif name in ("common", "mixed"):
                assert len(positives) == len(corpus)
            elif name == "ties":
                assert len(positives) >= 2
                assert len({score for _, score in positives}) == 1
                assert positives == sorted(positives)
            else:
                assert not positives
            tested_queries += 1

    bad_inputs = [
        (TypeError, lambda: BruteBM25("single document")),
        (TypeError, lambda: BruteBM25([b"text"])),
        (TypeError, lambda: engine.search(None, 0)),
        (ValueError, lambda: engine.search("word", -1)),
        (TypeError, lambda: engine.search("word", 1.5)),
        (ValueError, lambda: BruteBM25([], k1=-0.1)),
        (ValueError, lambda: BruteBM25([], b=1.1)),
        (ValueError, lambda: BruteBM25([], b=-0.1)),
        (ValueError, lambda: BruteBM25(["x x"], k1=sys.float_info.max)),
        (ValueError, lambda: BruteBM25(["", "x"], k1=sys.float_info.max, b=1)),
        (ValueError, lambda: workload(-1)),
        (ValueError, lambda: workload(1, tokens=0)),
        (ValueError, lambda: workload(1, per_group=-1)),
        (ValueError, lambda: natural(-1)),
        (ValueError, lambda: natural(1, per_group=-1)),
    ]
    for value in (math.nan, math.inf, -math.inf):
        bad_inputs.append((ValueError, lambda x=value: BruteBM25([], k1=x)))
        bad_inputs.append((ValueError, lambda x=value: BruteBM25([], b=x)))
    for error, operation in bad_inputs:
        _expect_error(error, operation)
    return {
        "exact_comparisons": checks,
        "workload_queries": tested_queries,
        "natural_queries": len(natural_queries),
        "invalid_inputs": len(bad_inputs),
    }


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
