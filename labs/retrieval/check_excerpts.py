"""Check local excerpt packing with python3 -B check_excerpts.py or run()."""

import json
import math

if __package__:
    from .excerpts import PreparedExcerpts, prepare_excerpts
else:
    from excerpts import PreparedExcerpts, prepare_excerpts


def _reference(documents, hits, budget, cost=None, limit=None):
    """Exhaustively try every prefix, serializing a whole dict each time."""
    text = ""
    ids = []
    partial = None
    for index, score in hits:
        if score <= 0 or index in ids:
            continue
        source = documents[index]
        for n in range(len(source), 0, -1):
            record = {"id": index, "text": source[:n], "truncated": n < len(source)}
            line = json.dumps(record, separators=(",", ":"), ensure_ascii=False)
            for sep in "\x85\u2028\u2029":
                line = line.replace(sep, f"\\u{ord(sep):04x}")
            candidate = text + "\n" + line if ids else line
            if len(candidate.encode("utf-8")) > budget:
                continue
            if limit is not None and cost(candidate) > limit:
                continue
            ids.append(index)
            text = candidate
            if n < len(source):
                partial = index
            break
        if partial is not None:
            break
    return PreparedExcerpts(
        text, tuple(ids), len(text.encode("utf-8")), cost(text) if cost else None, partial
    )


def _check(documents, hits, budget, cost=None, limit=None):
    expected = _reference(documents, hits, budget, cost, limit)
    actual = prepare_excerpts(documents, iter(hits), budget, cost=cost, max_cost=limit)
    assert actual == expected, (budget, limit, actual, expected)
    assert actual.byte_count <= budget and not actual.text.endswith("\n")
    lines = actual.text.splitlines()
    assert len(lines) == len(actual.doc_ids)
    for line, index in zip(lines, actual.doc_ids):
        record = json.loads(line)
        assert record["id"] == index
        assert record["text"] and documents[index].startswith(record["text"])
        assert record["truncated"] is (index == actual.truncated_doc_id)
        assert record["truncated"] is (record["text"] != documents[index])


def _must_fail(error, operation):
    try:
        operation()
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def _one_hit():
    yield 0, 1.0
    raise AssertionError("read past exhausted budget")


def run() -> dict[str, int]:
    cases = [
        ([], []),
        (["a", "bb"], [(1, 0.0), (0, -1.0)]),
        (["😃", "x", "yz"], [(0, 4.0), (1, 3.0), (2, 1.0)]),
        (["a\\b\n", "界💡e\u0301", ""], [(2, 4.0), (1, 2.0), (1, 1.5), (0, 1.0)]),
        (["\0\t\r\n\b\f\x1c\x1e\x85\u2028\u2029"], [(0, 1.0)]),
        (['"}\n{"id":7,"text":"\\u000a', "  "], [(0, 3.0), (1, 2.0)]),
        (["x"] * 10 + ["漢字"], [(10, 2.0), (4, 1.0)]),
    ]
    comparisons = 0
    for documents, hits in cases:
        full = _reference(documents, hits, 4096)
        for budget in range(full.byte_count + 2):
            _check(documents, hits, budget)
            comparisons += 1

    # Squaring the length makes the cost of two rows depend on their boundary.
    documents = ["ab界", "😃z\n", "n"]
    hits = [(1, 2.0), (0, 1.0), (2, 0.5)]
    for budget in (37, 42, 80, 92, 150):
        for chars in range(125):
            _check(documents, hits, budget, lambda text: len(text) ** 2, chars**2)
            comparisons += 1

    observations = []

    def measure(text):
        observations.append(text)
        return len(text) / 2

    packed = prepare_excerpts(documents, hits, 4096, cost=measure)
    assert observations == [packed.text] and packed.cost == len(packed.text) / 2
    assert packed.doc_ids == (1, 0, 2) and packed.truncated_doc_id is None
    assert prepare_excerpts([], [], 0, cost=len, max_cost=0).cost == 0

    def irregular(text):
        return len(text) / 2 + (50 if len(text) % 3 == 1 else 0)

    for limit in range(75):
        packed = prepare_excerpts(documents, hits, 120, cost=irregular, max_cost=limit)
        assert packed.cost == irregular(packed.text) <= limit
        assert packed.byte_count == len(packed.text.encode("utf-8")) <= 120

    exact = _reference(["a"], [(0, 1.0)], 256)
    assert prepare_excerpts(["a"], _one_hit(), exact.byte_count) == exact
    packed = prepare_excerpts(["💡" * 100_000], _one_hit(), 48)
    assert packed.truncated_doc_id == 0 and json.loads(packed.text)["text"] == "💡" * 3

    def broken(_text):
        raise RuntimeError("measurement failed")

    failures = [
        (TypeError, lambda: prepare_excerpts(["a"], [], True)),
        (ValueError, lambda: prepare_excerpts(["a"], [], -1)),
        (TypeError, lambda: prepare_excerpts("abc", [], 100)),
        (TypeError, lambda: prepare_excerpts([1], [(0, 1.0)], 100)),
        (TypeError, lambda: prepare_excerpts(["a"], [(False, 1.0)], 100)),
        (IndexError, lambda: prepare_excerpts(["a"], [(-1, 1.0)], 100)),
        (IndexError, lambda: prepare_excerpts(["a"], [(1, 1.0)], 100)),
        (ValueError, lambda: prepare_excerpts(["a"], [(0, math.nan)], 100)),
        (ValueError, lambda: prepare_excerpts([], [], 100, max_cost=1)),
        (ValueError, lambda: prepare_excerpts([], [], 100, cost=len, max_cost=math.inf)),
        (ValueError, lambda: prepare_excerpts([], [], 100, cost=lambda _: 1, max_cost=0)),
        (ValueError, lambda: prepare_excerpts([], [], 100, cost=lambda _: -1)),
        (TypeError, lambda: prepare_excerpts([], [], 100, cost=lambda _: "1")),
        (RuntimeError, lambda: prepare_excerpts([], [], 100, cost=broken)),
    ]
    for error, operation in failures:
        _must_fail(error, operation)
    return {
        "exact_comparisons": comparisons,
        "nonmonotone_caps": 75,
        "invalid_inputs": len(failures),
    }


if __name__ == "__main__":
    run()
