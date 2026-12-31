"""Build expected tuples independently alongside the input notation."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def exact(value, expected):
    assert type(value) is type(expected)
    if type(expected) is tuple:
        assert len(value) == len(expected)
        for got, want in zip(value, expected):
            exact(got, want)
    else:
        assert value == expected


def check(source, params, expr):
    assert source.isascii() and len(source) <= 1024 and len(params) <= 64
    original = tuple(params.items())
    answer = parse(source, params)
    assert tuple(params.items()) == original
    exact(answer, (params["n"], expr))


def generated(i):
    rng = Random(3821 + i)
    cap = 10**30
    sign = 1 if i % 2 else -1
    params = {"n": (0, 1, 7, 10**15)[i % 4], "rate": sign*rng.randint(1, 10**6),
              "fee": rng.randint(-10**6, 10**6), "extra_2": -sign*10**6}
    gap = ("", " ", "", "   ")[i % 4]
    ops = ("<", ">=", "==", "!=", ">", "<=")

    def test(j, coefficients):
        a, b, c = "A"+str(j), "b_"+str(j), "C"+str(j)
        params.update(zip((a, b, c), coefficients))
        op = ops[(i+j) % len(ops)]
        text = gap.join((a, "*", "x", "*", "x", "+", b, "*", "x", "+", c, op, "0"))
        if (i+j) % 3 == 1:
            text = "(" + text + ")"
        return text, ("if", op, *coefficients)

    t0, p0 = test(0, (sign*cap, -sign*cap, rng.randint(-cap, cap)))
    t1, p1 = test(1, (0, -sign, 0))
    t2, p2 = test(2, (-sign, 7, -sign*cap))
    u = rng.randint(0, 10**6)
    v = rng.randint(1, 10**6)
    fee, rate, extra = params["fee"], params["rate"], params["extra_2"]

    a = f"fee-x*rate+-{u} if {t0} else (x+extra_2)*(x-{v})"
    a_tree = p0 + (("+", ("-", fee, ("*", "x", rate)), -u),
                   ("*", ("+", "x", extra), ("-", "x", v)))
    b = f"x*x--{v} if {t1} else (-{u})*x*rate"
    b_tree = p1 + (("-", ("*", "x", "x"), -v),
                   ("*", ("*", -u, "x"), rate))

    if i % 4 == 0:
        # The unparenthesized second conditional is the entire else arm.
        text = f"({a}) if {t2} else {b}"
        wanted = p2 + (a_tree, b_tree)
    elif i % 4 == 1:
        text = f"({a})*({b})-rate if {t2} else x"
        wanted = p2 + (("-", ("*", a_tree, b_tree), rate), "x")
    elif i % 4 == 2:
        text = f"-{v}+(x if {t2} else ({b}))*({a})"
        wanted = ("+", -v, ("*", p2 + ("x", b_tree), a_tree))
    else:
        text = f"(({a})) * (x-({b}) if {t2} else -0) + fee"
        wanted = ("+", ("*", a_tree, p2 + (("-", "x", b_tree), 0)), fee)

    source = f"sum({gap}{text} for x in range(n){gap})"
    check(source, params, wanted)


def boundaries():
    source = "sum(-1000000 if a*x*x+b*x+c<=0 else 1000000 for x in range(n))"
    params = {"n": 10**15, "a": 1, "b": 0, "c": -3}
    for sign in (1, -1, 1):
        params.update(a=sign*10**30, b=-sign*10**30, c=sign)
        check(source, params, ("if", "<=", params["a"], params["b"], sign,
                               -10**6, 10**6))

    params = {"n": 13, "a": 2, "b": -3, "c": 7}
    condition = ("if", "!=", 2, -3, 7)
    product = "x"
    for _ in range(7):
        product = ("*", product, "x")
    for predicate in ("a*x*x+b*x+c", "((a*x)*x)+(b*x)+(c)",
                      "(a*(x*x)) + ((b*x) + c)"):
        source = f"  sum ( x*x*x*x*x*x*x*x if ({predicate}) != 0 else 0 for x in range ( n ) ) "
        check(source, params, condition + (product, 0))

    # Twenty-two left-associated additions, then one enclosing conditional.
    deep = "x"
    for _ in range(22):
        deep = ("+", deep, 1)
    check("sum(x" + "+1"*22 + " if a*x*x+b*x+c!=0 else -0 for x in range(n))",
          params, condition + (deep, 0))

    # A balanced tree of 47 leaves occupies 93 nodes before the last branch.
    def balanced(count):
        if count == 1:
            return "7", 7
        left, lval = balanced(count // 2)
        right, rval = balanced(count - count // 2)
        return "(" + left + "-" + right + ")", ("-", lval, rval)

    text, tree = balanced(47)
    check(f"sum({text} if a*x*x+b*x+c!=0 else x for x in range(n))",
          params, condition + (tree, "x"))

    # All 64 parameter slots and exactly 1,024 ASCII bytes.
    params = {"n": 0}
    text = tree = "x"
    for j in range(21):
        params.update({f"a{j}": j+1, f"b{j}": -j, f"c{j}": 2*j})
        text = f"{j} if a{j}*x*x+b{j}*x+c{j}<0 else " + text
        tree = ("if", "<", j+1, -j, 2*j, j, tree)
    source = f"sum({text} for x in range(n))"
    source = source.replace(" for x", " "*(1024-len(source)) + " for x")
    assert len(params) == 64 and len(source) == 1024
    check(source, params, tree)


if __name__ == "__main__":
    for seed in range(576):
        generated(seed)
    boundaries()
