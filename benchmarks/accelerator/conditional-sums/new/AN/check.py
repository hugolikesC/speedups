"""Check the literal source and the cabinet program in percentage units."""

import ast
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, _program, direct, generate


def check_source():
    assert type(SOURCE) is str and SOURCE.isascii() and SOURCE.isprintable()
    assert len(SOURCE) <= 1024
    tree = ast.parse(SOURCE, mode="eval").body
    body = ast.parse(inspect.getsource(direct)).body[0].body
    assert isinstance(body[-1], ast.Return)
    assert ast.dump(tree) == ast.dump(body[-1].value)
    predicates = [node.test for node in ast.walk(tree) if isinstance(node, ast.IfExp)]
    assert len({ast.dump(test) for test in predicates}) == 3
    coefficients = set()
    for test in predicates:
        names = {v.id for v in ast.walk(test) if isinstance(v, ast.Name)} - {"x"}
        assert len(names) == 3
        coefficients.update(names)
    names = {v.id for v in ast.walk(tree) if isinstance(v, ast.Name)}
    return names - {"x", "sum", "range"}, coefficients


def checked(seed, n, names, coefficients):
    params = generate(seed, n)
    assert params == generate(seed, n)
    assert type(params) is dict and set(params) == names
    assert params["n"] == n
    for name, value in params.items():
        assert type(name) is str and type(value) is int
        if name != "n":
            assert abs(value) <= (10**30 if name in coefficients else 1000000)
    assert params["curve"] != 0 and params["arch"] != 0
    return params


def raw_power(settings, n, remaining):
    wet, dry, vent, control, low, high, standby, extraction = settings
    # Compare unexpanded fractions by multiplying through by the denominator.
    moisture = 100 * remaining**2
    if moisture <= dry * n**2:
        fan = standby
    elif moisture <= wet * n**2:
        fan = high
    else:
        fan = low
    if 100 * remaining * (n - remaining) >= vent * n**2:
        fan += extraction
    return control + fan


def hand_case():
    # Ten minutes with wet, dry and exhaust thresholds of 64, 9 and 16 percent.
    # Ties move the fan to its next stage and keep the exhaust running.
    params = dict(n=10, controller=8, gentle=20, main_fan=60, idle=5, exhaust=90,
                  curve=1, slope=-20, wet_gap=36, dry_gap=91,
                  arch=-1, span=10, vent_gap=-16)
    assert direct(params) == 8*10 + 20*2 + 60*5 + 5*3 + 90*7 == 1065


def check_long(seed, names, coefficients):
    n = 10**15
    params = checked(seed, n, names, coefficients)
    settings = _program(seed)
    observed = set()
    for x in (0, 1, n//8, n//4, n//2, 3*n//4, n-2, n-1):
        mass = params["curve"] * x*x + params["slope"] * x
        vent = params["arch"] * x*x + params["span"] * x + params["vent_gap"]
        fan = "gentle" if mass + params["wet_gap"] > 0 else "main_fan"
        if mass + params["dry_gap"] <= 0:
            fan = "idle"
        watts = params["controller"] + params[fan]
        if vent >= 0:
            watts += params["exhaust"]
        assert watts == raw_power(settings, n, n - x)
        observed.add(watts)
    assert len(observed) >= 3


if __name__ == "__main__":
    fields, coeffs = check_source()
    hand_case()
    cases = 0
    for seed in (-51, 0, 1, 2, 9, 29, 101, 2**61 + 5):
        settings = _program(seed)
        for length in (*range(25), 31, 47, 60, 99, 100, 123, 237):
            parameters = checked(seed, length, fields, coeffs)
            answer = direct(parameters)
            expected = sum(raw_power(settings, length, r) for r in range(1, length + 1))
            assert type(answer) is int and answer == expected
            cases += 1
        check_long(seed, fields, coeffs)
    assert cases == 256
    assert generate(1, 60) != generate(2, 60)
