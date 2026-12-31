"""Validate the query grammar and replay every eligible tuple literally."""

import ast
import builtins
import keyword
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


TESTS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}


def name(node, used):
    assert isinstance(node, ast.Name)
    key = node.id
    assert key.isascii() and key.isidentifier() and key[0].isalpha()
    assert not keyword.iskeyword(key) and not hasattr(builtins, key)
    assert key not in used
    used.add(key)
    return key


def decimal(node, source):
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1000000
    assert source[node.col_offset:node.end_col_offset] == str(node.value)
    return node.value


def field(node, source):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert decimal(node.slice, source) < 4
    return node.value.id


def shape(node, source, variables):
    if isinstance(node, ast.Constant):
        decimal(node, source)
    elif isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        value = decimal(node.operand, source)
        assert source[node.col_offset:node.end_col_offset] == "-" + str(value)
    elif isinstance(node, ast.Subscript):
        assert field(node, source) in variables
    else:
        assert isinstance(node, ast.BinOp) and type(node.op) in OPS
        ln, ld, lt = shape(node.left, source, variables)
        rn, rd, rt = shape(node.right, source, variables)
        terms = lt * rt if isinstance(node.op, ast.Mult) else lt + rt
        return 1 + ln + rn, 1 + max(ld, rd), terms
    return 1, 1, 1


def inspect_query(source, data, used):
    assert type(source) is str and 0 < len(source) <= 800
    assert source.isascii() and source.isprintable() and source == source.strip()
    statement, = ast.parse(source).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert isinstance(call, ast.Call) and not call.keywords
    assert isinstance(call.func, ast.Name) and call.func.id == "sum"
    query, = call.args
    assert isinstance(query, ast.GeneratorExp) and 1 <= len(query.generators) <= 8
    tables, variables = set(), set()
    for clause in query.generators:
        row = name(clause.target, used)
        tables.add(name(clause.iter, used))
        assert not clause.is_async and len(clause.ifs) <= 1
        if clause.ifs:
            condition, = clause.ifs
            assert isinstance(condition, ast.Compare)
            test, = condition.ops
            rhs, = condition.comparators
            assert type(test) in TESTS
            a, b = field(condition.left, source), field(rhs, source)
            assert (a == row and b in variables) or (b == row and a in variables)
        variables.add(row)
    nodes, depth, terms = shape(query.elt, source, variables)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    assert type(data) is dict and set(data) == tables
    for rows in data.values():
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
        assert len({row[0] for row in rows}) <= 3
    return query


def replay(query, data):
    # Retain every physical row. Count row visits, comparisons and
    # arithmetic nodes, including the two field reads for a comparison.
    positions = {}
    visits = matches = zeros = 0
    wide = False

    def read(node):
        return positions[node.value.id][node.slice.value]

    def arithmetic(node):
        nonlocal visits, wide
        visits += 1
        if isinstance(node, ast.Subscript):
            return read(node)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            return -node.operand.value
        a = arithmetic(node.left)
        b = arithmetic(node.right)
        value = OPS[type(node.op)](a, b)
        if not -(1 << 63) <= value < 1 << 63:
            wide = True
        return value

    def walk(level):
        nonlocal visits, matches, zeros
        if level == len(query.generators):
            value = arithmetic(query.elt)
            matches += 1
            zeros += value == 0
            return value
        clause = query.generators[level]
        total = 0
        for row in data[clause.iter.id]:
            visits += 1
            assert visits < 100000
            positions[clause.target.id] = row
            if clause.ifs:
                condition = clause.ifs[0]
                visits += 3
                test = TESTS[type(condition.ops[0])]
                if not test(read(condition.left), read(condition.comparators[0])):
                    continue
            total += walk(level + 1)
        return total

    answer = walk(0)
    assert visits < 100000
    return answer, matches, zeros, wide


def main():
    records = cases()
    assert len(records) == 8
    labels, sources, used = set(), set(), set()
    wide_to_small = positive_large = negative_large = False
    all_zero = no_match = sum_only = False
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, source, data, expected = record
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable()
        assert label not in labels and source not in sources
        labels.add(label)
        sources.add(source)
        assert type(expected) is int
        query = inspect_query(source, data, used)
        answer, matches, zeros, wide = replay(query, data)
        assert type(answer) is int and answer == expected, (label, expected, answer)
        no_match |= matches == 0
        all_zero |= matches > 0 and matches == zeros
        wide_to_small |= wide and -(1 << 63) <= answer < 1 << 63
        sum_only |= not wide and answer >= 1 << 63
        positive_large |= answer >= 1 << 63
        negative_large |= answer < -(1 << 63)
    assert wide_to_small and positive_large and negative_large
    assert no_match and all_zero and sum_only


if __name__ == "__main__":
    main()
