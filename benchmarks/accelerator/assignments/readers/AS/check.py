"""Recover coefficient rows independently from scalar syntax-tree walks."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def constant(node, depth=1):
    assert depth <= 16
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return True
    if isinstance(node, ast.Name):
        return False
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return constant(node.operand, depth+1)
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))
    a, b = constant(node.left, depth+1), constant(node.right, depth+1)
    if isinstance(node.op, ast.Mult):
        assert a or b
    return a and b


def statements(source, names):
    assert source.isascii() and len(source) <= 1024
    tree = ast.parse(source)
    assert 1 <= len(tree.body) <= 12
    assert sum(isinstance(n, ast.expr) for n in ast.walk(tree)) <= 200
    program = []
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            target, = stmt.targets
            op = None
        else:
            assert isinstance(stmt, ast.AugAssign)
            target, op = stmt.target, stmt.op
        if isinstance(target, ast.Tuple):
            assert isinstance(stmt.value, ast.Tuple) and op is None
            targets = tuple(node.id for node in target.elts)
            rhs = stmt.value.elts
        else:
            targets, rhs = (target.id,), (stmt.value,)
        assert len(targets) == len(rhs) == len(set(targets))
        assert set(targets) <= set(names)
        for node in rhs:
            assert sum(isinstance(k, ast.expr) for k in ast.walk(node)) <= 48
            is_constant = constant(node)
            if isinstance(op, ast.Mult):
                assert is_constant
        program.append((targets, op, rhs))
    return program


def arithmetic(op, a, b):
    if isinstance(op, ast.Add):
        return a + b
    if isinstance(op, ast.Sub):
        return a - b
    if isinstance(op, ast.Mult):
        return a * b
    raise AssertionError("unexpected operation")


def scalar(node, state):
    if isinstance(node, ast.Name):
        return state[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        return -node.operand.value
    return arithmetic(node.op, scalar(node.left, state), scalar(node.right, state))


def trace(program, names, initial):
    state = dict(zip(names, initial))
    snapshots = []
    for targets, op, terms in program:
        before = state.copy()
        for target, term in zip(targets, terms):
            x = scalar(term, before)
            state[target] = x if op is None else arithmetic(op, before[target], x)
        snapshots.append(tuple(state[name] for name in names))
    return snapshots


def check(source, names):
    program = statements(source, names)
    d = len(names)
    zeros = trace(program, names, (0,) * d)
    basis = [trace(program, names, tuple(int(i == j) for i in range(d)))
             for j in range(d)]
    for line, offsets in enumerate(zeros):
        expected = tuple(
            tuple(column[line][i] - offset for column in basis) + (offset,)
            for i, offset in enumerate(offsets)
        )
        assert all(abs(x) <= 1000000 for row in expected for x in row)
    got = parse(source, names)
    assert type(got) is tuple and all(type(row) is tuple for row in got)
    assert all(type(x) is int for row in got for x in row)
    assert got == expected, (source, names, got, expected)
    signed = tuple((-1)**i * (37*i + 3) for i in range(d))
    result = tuple(sum(x * a for x, a in zip(signed, row)) + row[-1] for row in got)
    assert result == trace(program, names, signed)[-1]


def edge_cases():
    pair = ("x", "y")
    check("x += 2\ny += x", pair)
    check("x, y = x+2, y+x", pair)
    check("x, y = y, x\nx *= -2\ny -= x - -7", pair)
    check("x=0\ny=x+x\nx=3*y--2\ny*=2*-3+6", pair)
    check("x= -2 * (x - y * (4 - 2)) - 7 - 2\ny += (x - (y - -7))", pair)
    check("x, y = -1000000*x+1000000*y-1000000, 1000000*x-1000000*y+1000000", pair)
    check("x=1000000*(1000000*(x-y))-999999*(1000000*(x-y))-1000000", pair)
    check("x = (2*(1000000+48576)*x-y)+y-2*(1000000+48576)*x+7", pair)
    check("x = (1000000*1000000*1000000-1000000*(1000000*1000000))+y", pair)
    check("a, b = a+b+c, a+b+c\nc = 17\na *= 0\nb -= a+c", ("c", "a", "b"))
    check("u = -1000000\nu *= (2 - 3)\nu = 1 - 2 - 3 - 4", ("u",))
    check("x" + " " * 1018 + "= y+1", pair)
    check("x=" + "y-(" * 15 + "x" + ")" * 15, pair)
    check("x *= ((- 2)) * (1- - 3)\ny -= x * ((-1)) - - 4", pair)
    fields = tuple("q" + str(i) for i in range(10))
    check("q0,q1,q2,q3,q4,q5,q6,q7,q8,q9=q9,q8,q7,q6,q5,q4,q3,q2,q1,q0\n"
          "q0+=q9\nq1+=q0\nq2+=q1\nq3+=q2\nq4+=q3\nq5+=q4\n"
          "q6+=q5\nq7+=q6\nq8+=q7\nq9+=q8\nq5-=q0", fields)
    check("q8=1000000*q0-1000000*q1+1000000*q2-1000000*q3+1000000*q4"
          "-1000000*q5+1000000*q6-1000000*q7+1000000*q8-1000000*q9-1000000",
          fields)


def example(rng, d):
    pool = ("a", "a2", "a_2", "A", "tax", "taxRate", "u_8", "amount", "Q2", "carry")
    names = tuple(rng.sample(pool, d))
    lines = []
    for _ in range(rng.randint(2, 5)):
        a, b, c = (rng.choice(names) for _ in range(3))
        target = rng.choice(names)
        op = rng.choice(("=", "=", "+=", "-=", "*=", ","))
        gap = " " * rng.randrange(3)
        if op == "," and d >= 2:
            targets = rng.sample(names, rng.randint(2, min(d, 3)))
            terms = [rng.choice((a, b, c, "0", "-3", a+"-"+b, c+"+1")) for _ in targets]
            sep = "," + gap
            lines.append(sep.join(targets) + gap + "=" + gap + sep.join(terms))
            continue
        if op == "*=":
            term = rng.choice(("0", "-2", "1-3", "(3+-1)*-1", "-1*-1-1"))
        else:
            if op == ",":
                op = "="
            term = rng.choice((
                a, str(rng.randint(-9, 9)), a + " + " + b + " + " + a,
                f"{a}-{b}-{c}*-2", f"({a} - {b} + 2) * (1--2) - {c}",
                f"(-2 + 3)*({b} - ({c} + 1))", f"{a}--3+{b}*2*2",
                f"2*({a}+{b})-({a}+{b})*2", f"(({a})) + {b} * (2 - 5)",
            ))
        lines.append(target + gap + op + gap + term)
    return "\n".join(lines), names


if __name__ == "__main__":
    edge_cases()
    rng = Random(5055)
    unique = set()
    for trial in range(420):
        source, names = example(rng, trial % 10 + 1)
        unique.add((source, names))
        check(source, names)
    assert len(unique) >= 400
    print(len(unique), "generated blocks and 16 fixed examples passed")
