"""Check the syntax, row bounds and exact totals of the eight stars."""

import ast
import builtins
from collections import Counter
from itertools import product
import keyword
import operator
from pathlib import Path
import re
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def number(node, source):
    assert isinstance(node, ast.Constant) and type(node.value) is int
    assert 0 <= node.value <= 1000000
    assert ast.get_source_segment(source, node) == str(node.value)
    return node.value


def column(node, source):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert number(node.slice, source) <= 3
    return node.value.id


def arithmetic(node, variables, source):
    if isinstance(node, ast.Constant):
        number(node, source)
        return 1, 1, 1
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        value = number(node.operand, source)
        assert ast.get_source_segment(source, node) == "-" + str(value)
        return 1, 1, 1
    if isinstance(node, ast.Subscript):
        assert column(node, source) in variables
        return 1, 1, 1
    assert isinstance(node, ast.BinOp)
    assert isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, h, p = arithmetic(node.left, variables, source)
    b, k, q = arithmetic(node.right, variables, source)
    terms = p * q if isinstance(node.op, ast.Mult) else p + q
    return 1 + a + b, 1 + max(h, k), terms


def validate(source, data, used):
    assert type(source) is str and 0 < len(source) <= 800
    assert re.fullmatch(r"[A-Za-z0-9_ +*<>=!()\[\]-]+", source)
    module = ast.parse(source)
    assert len(module.body) == 1 and isinstance(module.body[0], ast.Expr)
    call = module.body[0].value
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords and len(call.args) == 1
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 8
    variables = []
    tables = []
    for clause in gen.generators:
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        var, table = clause.target.id, clause.iter.id
        for name in (var, table):
            assert name[0].isalpha() and name.isascii() and name.isidentifier()
            assert name not in used and not keyword.iskeyword(name)
            assert name not in vars(builtins)
            used.add(name)
        assert len(clause.ifs) <= (1 if variables else 0)
        if clause.ifs:
            test = clause.ifs[0]
            assert isinstance(test, ast.Compare) and len(test.ops) == 1
            assert isinstance(test.ops[0], (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE))
            left = column(test.left, source)
            right = column(test.comparators[0], source)
            assert {left, right} == {variables[0], var}
        variables.append(var)
        tables.append(table)
    nodes, height, terms = arithmetic(gen.elt, variables, source)
    assert nodes <= 95 and height <= 32 and terms <= 64
    assert type(data) is dict and set(data) == set(tables)
    for rows in data.values():
        assert type(rows) is tuple and len(rows) <= 256
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    return gen


def amount(node, env):
    if isinstance(node, ast.Subscript):
        return env[node.value.id][node.slice.value]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    left, right = amount(node.left, env), amount(node.right, env)
    if isinstance(node.op, ast.Add):
        return left + right
    if isinstance(node.op, ast.Sub):
        return left - right
    return left * right


def accepted(clause, env):
    if not clause.ifs:
        return True
    test = clause.ifs[0]
    operations = {
        ast.Eq: operator.eq, ast.NotEq: operator.ne,
        ast.Lt: operator.lt, ast.LtE: operator.le,
        ast.Gt: operator.gt, ast.GtE: operator.ge,
    }
    return operations[type(test.ops[0])](amount(test.left, env), amount(test.comparators[0], env))


def weighted(gen, data):
    # Collapse only identical whole rows. Preserve all correlations by
    # evaluating the full expression on each distinct qualifying tuple.
    counted = {name: Counter(rows) for name, rows in data.items()}
    visits = sum(map(len, data.values()))
    root, *leaves = gen.generators
    total = 0
    for row, copies in counted[root.iter.id].items():
        env = {root.target.id: row}
        groups = []
        for leaf in leaves:
            matches = []
            for child, count in counted[leaf.iter.id].items():
                visits += 1
                env[leaf.target.id] = child
                if accepted(leaf, env):
                    matches.append((child, count))
            groups.append(matches)
        for options in product(*groups):
            visits += 1
            assert visits < 100000
            multiplicity = copies
            for leaf, (child, count) in zip(leaves, options):
                env[leaf.target.id] = child
                multiplicity *= count
            total += multiplicity * amount(gen.elt, env)
    return total, visits


def literal(gen, data):
    env = {}
    visits = 0

    def loop(i):
        nonlocal visits
        if i == len(gen.generators):
            return amount(gen.elt, env)
        clause = gen.generators[i]
        total = 0
        for row in data[clause.iter.id]:
            visits += 1
            env[clause.target.id] = row
            if accepted(clause, env):
                total += loop(i + 1)
        return total

    return loop(0), visits


def main():
    records = cases()
    assert len(records) == 8
    labels, sources, used, answers = set(), set(), set(), set()
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, source, data, expected = record
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        assert source not in sources and type(expected) is int
        labels.add(label)
        sources.add(source)
        answers.add(expected)
        gen = validate(source, data, used)
        result, visits = weighted(gen, data)
        assert result == expected, (label, result, expected)
        for use_middle in (False, True):
            tiny = {}
            for name, rows in data.items():
                j = len(rows) // 2 if use_middle else len(rows) - 1
                tiny[name] = rows if len(rows) <= 2 else (rows[0], rows[j])
            small, grouped_visits = weighted(gen, tiny)
            direct, loop_visits = literal(gen, tiny)
            visits += grouped_visits + loop_visits
            assert small == direct, label
        assert visits < 100000
    assert -(1 << 63) in answers and (1 << 63) in answers
    assert min(answers) < -(1 << 63) and max(answers) > (1 << 63)


if __name__ == "__main__":
    main()
