"""Check the restricted expression trees and enumerate every matching row tuple."""

import ast
import builtins
import keyword
import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def identifier(node, taken):
    assert isinstance(node, ast.Name)
    name = node.id
    assert name.isascii() and name.isidentifier() and name[0].isalpha()
    assert name not in taken and not keyword.iskeyword(name)
    taken.add(name)
    return name


def field(node, variables, source):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert node.value.id in variables
    sub = node.slice
    assert isinstance(sub, ast.Constant) and type(sub.value) is int
    assert 0 <= sub.value <= 3
    assert source[sub.col_offset:sub.end_col_offset] == str(sub.value)
    return node.value.id


def arithmetic(node, variables, source):
    # These formulas use only fields at the leaves. Track the variables
    # of each distributed monomial without computing any coefficients.
    if isinstance(node, ast.Subscript):
        return 1, 1, [{field(node, variables, source)}]
    assert isinstance(node, ast.BinOp)
    assert type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    a, depth_a, left = arithmetic(node.left, variables, source)
    b, depth_b, right = arithmetic(node.right, variables, source)
    if isinstance(node.op, ast.Mult):
        products = [x | y for x in left for y in right]
    else:
        products = left + right
    return a + b + 1, 1 + max(depth_a, depth_b), products


def inspect_query(source, data):
    assert type(source) is str and 0 < len(source) <= 800
    assert all(" " <= char <= "~" for char in source)
    tree = ast.parse(source)
    assert len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr)
    call = tree.body[0].value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 8
    taken = set(vars(builtins))
    tables = set()
    variables = set()
    for clause in gen.generators:
        assert not clause.is_async
        name = identifier(clause.target, taken)
        tables.add(identifier(clause.iter, taken))
        assert len(clause.ifs) <= 1
        if clause.ifs:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == len(test.comparators) == 1
            assert type(test.ops[0]) in (ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq)
            scope = variables | {name}
            left = field(test.left, scope, source)
            right = field(test.comparators[0], scope, source)
            assert (left == name and right in variables) or (right == name and left in variables)
        variables.add(name)
    nodes, depth, products = arithmetic(gen.elt, variables, source)
    assert nodes <= 95 and depth <= 32 and 1 <= len(products) <= 64
    assert all(product == variables for product in products)
    assert type(data) is dict and set(data) == tables
    for rows in data.values():
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    return gen


def enumerate_query(gen, data):
    ops = {
        ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Gt: operator.gt,
        ast.GtE: operator.ge, ast.Lt: operator.lt, ast.LtE: operator.le,
    }
    rows = {}
    visits = 0
    largest = 0

    def read(node):
        return rows[node.value.id][node.slice.value]

    def product(node):
        nonlocal visits, largest
        visits += 1
        assert visits < 100000
        if isinstance(node, ast.Subscript):
            return read(node)
        value = ops[type(node.op)](product(node.left), product(node.right))
        largest = max(largest, abs(value))
        return value

    def walk(level):
        nonlocal visits
        if level == len(gen.generators):
            return product(gen.elt)
        clause = gen.generators[level]
        subtotal = 0
        for row in data[clause.iter.id]:
            visits += 1
            assert visits < 100000
            rows[clause.target.id] = row
            if clause.ifs:
                gate = clause.ifs[0]
                if not ops[type(gate.ops[0])](read(gate.left), read(gate.comparators[0])):
                    continue
            subtotal += walk(level + 1)
        return subtotal

    answer = walk(0)
    return answer, largest


def main():
    entries = cases()
    assert len(entries) == 8 and entries == cases()
    labels, formulas, answers = set(), set(), set()
    wide_to_small = 0
    limit = 1 << 63
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 4
        label, source, data, expected = entry
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 0 < len(label) <= 32 and label not in labels
        assert source not in formulas and type(expected) is int
        gen = inspect_query(source, data)
        actual, largest = enumerate_query(gen, data)
        assert type(actual) is int and actual == expected, (label, actual, expected)
        if -limit <= actual < limit and largest >= limit:
            wide_to_small += 1
        labels.add(label)
        formulas.add(source)
        answers.add(actual)
    assert {-limit, limit - 1, 0} <= answers
    assert min(answers) < -limit and max(answers) >= limit and wide_to_small >= 2


if __name__ == "__main__":
    main()
