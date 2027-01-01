"""A packing bill accidentally combines two different carton counts.

The two packing rules differ in carton size, starting stock or daily
inflow. A charge may reuse just one rounded count. When the bill compares
two counts, only the left one may also appear in the charge.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    size, other = rng.sample((7, 11, 13, 17, 19), 2)
    stock = rng.randint(1, 4)
    params = {"n": rng.randint(90, 180), "size": size, "stock": stock}

    left = "((2 * x + stock) // size)"
    alternate = "((2 * x + stock) // other)"
    variations = (
        (alternate, {"other": other}),
        ("((2 * x + stock) // 5)", {}),
        ("((2 * x + reserve) // size)", {"reserve": stock + 1}),
        ("((3 * x + stock) // size)", {}),
        ("((-x + stock) // size)", {}),
    )
    for right, extra in variations:
        for charge in (
            f"{left} + 2 * {right}",
            f"({right} - {left})**2",
            f"({left} + x) * {left} * {right}",
        ):
            yield f"sum({charge} for x in range(n))", {**params, **extra}

    # Each comparison is valid. The filtered payment and both conditional
    # positions test the mistake of adding the right count to the left.
    mixed = f"{left} + {alternate}"
    different = f"{left} != {alternate}"
    for source in (
        f"sum({mixed} for x in range(n) if {different})",
        f"sum({mixed} if {different} else x for x in range(n))",
        f"sum(x if {left} == {alternate} else {mixed} for x in range(n))",
    ):
        yield source, dict(params, other=other)
