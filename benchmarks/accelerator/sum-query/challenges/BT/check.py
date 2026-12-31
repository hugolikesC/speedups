"""Check the corpus with a small token grammar and independent totals."""

import builtins
import io
import keyword
import math
from pathlib import Path
import sys
import tokenize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stress import cases


def tokens(text):
    skip = {tokenize.INDENT, tokenize.DEDENT, tokenize.NEWLINE, tokenize.NL,
            tokenize.ENDMARKER, tokenize.COMMENT}
    return [t.string for t in tokenize.generate_tokens(io.StringIO(text).readline)
            if t.type not in skip]


def handwritten():
    """Extract tokens of each direct sum, ignoring string literal contents."""
    stream = iter(tokens((HERE / "stress.py").read_text(encoding="utf-8")))
    for token in stream:
        if token == "sum":
            assert next(stream) == "("
            body = [token, "("]
            depth = 1
            while depth:
                item = next(stream)
                body.append(item)
                depth += (item == "(") - (item == ")")
            yield body


def identifier(name):
    return (name.isascii() and name.isidentifier() and not name.startswith("_")
            and not keyword.iskeyword(name) and not hasattr(builtins, name))


def grammar(parts, data):
    pos = 0
    reads = set()
    rows = set()
    tables = set()
    exclusions = 0

    def take():
        nonlocal pos
        item = parts[pos]
        pos += 1
        return item

    def expect(s):
        assert take() == s, (pos, s)

    def field():
        name = take()
        assert identifier(name)
        expect("[")
        assert take() in {"0", "1", "2", "3"}
        expect("]")
        return name

    def atom():
        if parts[pos] == "(":
            take()
            result = expression()
            expect(")")
            return result
        if parts[pos] == "-" or parts[pos].isdecimal():
            negative = parts[pos] == "-"
            if negative:
                take()
            digits = take()
            assert digits.isdecimal() and int(digits) <= 1000000
            return 1 + negative, 1 + negative, 1
        reads.add(field())
        return 1, 1, 1

    def fold(operand, operators):
        nodes, depth, terms = operand()
        while parts[pos] in operators:
            op = take()
            n, d, t = operand()
            nodes += n + 1
            depth = 1 + max(depth, d)
            terms = terms * t if op == "*" else terms + t
        return nodes, depth, terms

    def product():
        return fold(atom, {"*"})

    def expression():
        return fold(product, {"+", "-"})

    expect("sum")
    expect("(")
    nodes, depth, terms = expression()
    assert nodes <= 64 and depth <= 16 and terms <= 64
    while parts[pos] == "for":
        take()
        row = take()
        expect("in")
        table = take()
        assert identifier(row) and identifier(table) and row != table
        assert {row, table}.isdisjoint(rows | tables)
        if parts[pos] == "if":
            take()
            left = field()
            op = take()
            assert op in {"==", "!=", "<", "<=", ">", ">="}
            exclusions += op == "!="
            right = field()
            assert (left == row and right in rows) or (right == row and left in rows)
        rows.add(row)
        tables.add(table)
    expect(")")
    assert pos == len(parts) and 1 <= len(rows) <= 8
    assert tables == data.keys() and reads <= rows and exclusions >= 3
    return terms


# Each expression below counts surviving choices by hand.
HAND = {
    # Hub 3 has three pumps and six binary choices for the remaining parts.
    "spares": 2 * 2 * 98 - 28 + 23 * 64 + 114 * 96,
    # The two alternating paths each use four coefficients of each sign.
    "stages": 2 * (10000 * 20000) ** 4,
    # Excluding token groups 10, 20 and 30 gives weighted totals -15, 20, 0.
    "rebates": 3 * 20 + 2 * (-15) * 2 + 4 * 5 * 3,
    # The first leg has two slots, the second just one.
    "routes": 2 * 7 + 6,
    # Sum the two packaging choices for each paper.
    "bundles": 63 * (20 - 20) + 64 * (24 - 25),
    "blackout": 0,  # Only tool 1 survives and both rooms exclude it.
    "vacant": 0,    # No coach.
    # The first lot has two tax rules. The second has one.
    "ledger": 2 * (-4) - 1999999 + 9,
}


def main():
    samples = list(cases())
    assert len(samples) == 8 and samples == list(cases())
    direct = list(handwritten())
    assert len(direct) == len(samples)
    labels = set()
    sources = set()
    for sample, body in zip(samples, direct):
        assert type(sample) is tuple and len(sample) == 4
        label, source, data, expected = sample
        assert type(label) is str and identifier(label) and label.islower()
        assert label not in labels
        labels.add(label)
        assert type(source) is str and source.isascii() and source.isprintable()
        assert len(source) <= 800 and source not in sources
        sources.add(source)
        assert type(data) is dict and all(type(key) is str for key in data)
        for table in data.values():
            assert type(table) is tuple
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1000000 for v in row)
        assert math.prod(max(1, len(t)) for t in data.values()) <= 2048
        parts = tokens(source)
        assert parts == body, label
        terms = grammar(parts, data)
        if label == "bundles":
            assert terms == 64
        assert type(expected) is int and expected == HAND[label], (label, expected)
    assert labels == HAND.keys()
    print("Eight queries match their handwritten sums and independent totals.")


if __name__ == "__main__":
    main()
