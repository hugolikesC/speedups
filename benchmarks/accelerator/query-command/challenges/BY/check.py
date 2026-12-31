"""Check the restricted syntax and enumerate the small reports literally."""

import ast
import builtins
from io import StringIO
import keyword
import operator
from pathlib import Path
import sys
import tokenize


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


ARITHMETIC = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}
COMPARISONS = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
}


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value <= 3
    return node.value.id


def dimensions(node, names, source):
    if isinstance(node, ast.BinOp):
        assert type(node.op) in ARITHMETIC
        ln, ld, lt = dimensions(node.left, names, source)
        rn, rd, rt = dimensions(node.right, names, source)
        terms = lt * rt if isinstance(node.op, ast.Mult) else lt + rt
        return ln + rn + 1, max(ld, rd) + 1, terms
    if isinstance(node, ast.Subscript):
        assert field(node) in names
    else:
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            assert isinstance(node.operand, ast.Constant)
            assert source[node.col_offset:node.end_col_offset] == "-" + str(node.operand.value)
            node = node.operand
        assert isinstance(node, ast.Constant) and type(node.value) is int
        assert 0 <= node.value <= 1000000
    return 1, 1, 1


def validate(source, data, used):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable()
    for token in tokenize.generate_tokens(StringIO(source).readline):
        assert token.type in (tokenize.NAME, tokenize.NUMBER, tokenize.OP,
                              tokenize.NEWLINE, tokenize.ENDMARKER)
        if token.type == tokenize.NUMBER:
            assert token.string.isdecimal() and token.string == str(int(token.string))
    tree = ast.parse(source)
    assert len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr)
    outer = tree.body[0].value
    assert isinstance(outer, ast.Call) and isinstance(outer.func, ast.Name)
    assert outer.func.id == "sum" and not outer.keywords and len(outer.args) == 1
    gen = outer.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 8
    assert type(data) is dict
    names, tables = set(), set()
    has_exclusion = False
    for clause in gen.generators:
        assert not clause.is_async and len(clause.ifs) <= 1
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        variable, table = clause.target.id, clause.iter.id
        for name in (variable, table):
            assert name[0].isalpha() and name.isascii() and name.isidentifier()
            assert not keyword.iskeyword(name) and name not in vars(builtins)
            assert name not in used
            used.add(name)
        if clause.ifs:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert len(test.comparators) == 1 and type(test.ops[0]) in COMPARISONS
            a, b = field(test.left), field(test.comparators[0])
            assert (a == variable and b in names) or (b == variable and a in names)
            has_exclusion |= isinstance(test.ops[0], ast.NotEq)
        names.add(variable)
        tables.add(table)
    assert has_exclusion and tables == data.keys()
    for rows in data.values():
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    count, depth, terms = dimensions(gen.elt, names, source)
    assert count <= 95 and depth <= 32 and terms <= 64
    return gen


def exhaustive(query, data):
    # Evaluate the original tree at each complete match. No expansion,
    # key aggregation or cancellation is used in this independent oracle.
    rows = {}
    visits = largest = 0

    def value(node):
        if isinstance(node, ast.Subscript):
            return rows[node.value.id][node.slice.value]
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            return -node.operand.value
        return ARITHMETIC[type(node.op)](value(node.left), value(node.right))

    def walk(index):
        nonlocal visits, largest
        if index == len(query.generators):
            contribution = value(query.elt)
            largest = max(largest, abs(contribution))
            return contribution
        clause = query.generators[index]
        total = 0
        for row in data[clause.iter.id]:
            visits += 1
            assert visits < 100000
            rows[clause.target.id] = row
            if clause.ifs:
                condition = clause.ifs[0]
                compare = COMPARISONS[type(condition.ops[0])]
                if not compare(value(condition.left), value(condition.comparators[0])):
                    continue
            total += walk(index + 1)
        return total

    answer = walk(0)
    return answer, visits, largest


def check():
    records = cases()
    assert len(records) == 8 and records == cases()
    labels, sources, names, answers = set(), set(), set(), set()
    peak = 0
    large_cancellation = False
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, source, data, expected = record
        assert type(label) is str and 0 < len(label) <= 32
        assert label.isascii() and label.isprintable() and label not in labels
        assert source not in sources and type(expected) is int
        labels.add(label)
        sources.add(source)
        query = validate(source, data, names)
        answer, visits, largest = exhaustive(query, data)
        assert type(answer) is int and answer == expected, (label, answer, expected)
        answers.add(answer)
        peak = max(peak, visits)
        if -(2**63) <= answer < 2**63 and largest > 2**63:
            large_cancellation = True
    assert large_cancellation
    assert {-(2**63), 2**63 - 1, -(2**63) - 1, 0} <= answers
    assert max(answers) >= 2**63
    print("Verified eight reports, maximum row visits", peak)


if __name__ == "__main__":
    check()
