"""Dense signed cubics in two variables, including a rounded second coordinate."""

from random import Random


def _basis(v, expanded):
    if expanded:
        return (
            "1", "x", v, "x*x", f"{v}*x", f"{v}*{v}",
            "x*x*x", f"x*{v}*x", f"{v}*x*{v}", f"{v}*{v}*{v}",
        )
    return (
        "1", "x", v, "x**2", f"x*{v}", f"{v}**2",
        "x**3", f"x**2*{v}", f"x*{v}**2", f"{v}**3",
    )


def _polynomial(basis, weights, order):
    return " ".join(f"{weights[i]:+d}*{basis[i]}" for i in order)


def cases(seed):
    rng = Random(seed)
    powers = _basis("y", False)
    products = _basis("y", True)
    quartics = ("x**3*x", "x**3*y", "x**2*y**2", "x*y**3", "y*y**3")

    # Put each monomial at both coefficient limits in turn. Reverse the
    # summation order and expand all powers for a second spelling.
    for high in range(10):
        low = (high + 1) % 10
        weights = rng.sample(range(2, 100), 10)
        for j in range(high % 2, 10, 2):
            weights[j] = -weights[j]
        weights[high] = 10**15
        weights[low] = -(10**15)
        order = rng.sample(range(10), 10)
        grid = _polynomial(powers, weights, order)
        yield grid, {}, True
        yield _polynomial(products, weights, reversed(order)), {}, True
        yield f"({grid}) - {powers[high]} + {powers[low]}", {}, True

        # A later subtraction cannot repair an excessive intermediate
        # coefficient or a fourth-degree product.
        yield f"({grid}) + {powers[high]} - {powers[high]}", {}, True
        yield f"({grid}) - {powers[low]} + {powers[low]}", {}, True
        fourth = quartics[high % len(quartics)]
        yield f"({grid}) + {fourth} - {fourth}", {}, True

        # Replace every y by the same floor. Compare an equivalent floor
        # written in a different order with one shifted by a single unit.
        p = {"a": rng.choice((-7, -3, 2, 5)), "b": rng.randint(-17, 17),
             "d": rng.randint(2, 13)}
        line = "((a*x+b)//d)"
        basis = _basis(line, high % 2 == 0)
        rounded = _polynomial(basis, weights, order)
        yield rounded, p.copy(), False
        yield f"({rounded}) + (((b+x*a)//d) - {line})", p.copy(), False
        yield f"({rounded}) + (((b+x*a+1)//d) - {line})", p.copy(), False
        if high % 2:
            yield rounded, p.copy(), True
        else:
            yield grid, {}, False

    # Independently generate the complete basis by cubing an affine form.
    # The constant term reaches the limit exactly at either sign of 100000.
    for shift in (-100001, -100000, -99999, 99999, 100000, 100001):
        yield "(x - y + offset)**3", {"offset": shift}, True
        yield "-(x + offset - y)**(3)", {"offset": shift}, True

    # Pair a small signed cube with its ten coefficients written out.
    for a, b in ((1, -3), (-2, 3), (-7, 2)):
        c = rng.randint(1, 11)
        coefficients = (
            c**3, 3*a*c**2, 3*b*c**2, 3*a**2*c, 6*a*b*c, 3*b**2*c,
            a**3, 3*a**2*b, 3*a*b**2, b**3,
        )
        yield "(a*x+b*y+c)**3", {"a": a, "b": b, "c": c}, True
        yield _polynomial(powers, coefficients, range(10)), {}, True
