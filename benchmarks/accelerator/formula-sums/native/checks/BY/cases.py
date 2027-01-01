"""Compare identical arithmetic with and without a second grid coordinate."""

from random import Random


def cases(seed):
    rng = Random(seed)
    slope = rng.choice((-1, 1)) * rng.randint(2, 23)
    bias = rng.randint(-80, -1)
    width = rng.randint(2, 29)
    unit = rng.choice(("width", "pack_size", "d2"))
    params = {
        "gain": slope, "bias": bias, unit: width, "rate": rng.randint(3, 21),
        "edge": 10**15, "two": 2,
    }
    rounded = f"((gain*x + bias) // ({unit}))"
    same = f"(({bias} + x * ({slope})) // {width})"

    # Expressions independent of the second coordinate, including failures
    # before a later cancellation could bring the degree or value back down.
    fragments = [
        "x", f"({slope})*x + ({bias})", "- - +x**3",
        "(x + gain) ** (2) * (x - bias)",
        "edge*x - edge*x + x", "edge*x + x - edge*x",
        "x**3 * 0 * x", "x**3 * x * 0",
        "100000 ** 3", "100001 ** 3", "x + 007",
    ]

    # Replace y with one parenthesized floor throughout each polynomial.
    # The last product has a large cross term that partially cancels.
    for v in ("y", rounded):
        fragments.extend((
            v, f"-{v}**2", f"(-{v})**((2))", f"(x-{v}) ** 3",
            f"rate * {v} + bias * x", f"x*x*{v} - x*{v}*{v}",
            f"(x+{v})*(x**2-x*{v}+{v}**2)",
            f"{v}*0", f"({v}-{v})*x**3", f"edge*(x-{v})",
            f"({v}+edge)**2", f"x**2*{v}**2", f"{v}**two",
            f"({v}**2)**2", f"({v}*x - x*{v} + 1)**3",
            f"(2+{v})*(750000000000000*{v} - 500000000000000*(1+{v}**2))",
        ))

    # Equivalent and conflicting floors, then forbidden dependencies that
    # disappear from the coefficients but remain in the input syntax.
    fragments.extend((
        f"{rounded} + {same}", f"({same}-{rounded})**3",
        f"{rounded} + ((gain*x+bias+1)//{unit})",
        f"0*{rounded} + ((gain*x+bias)//{width + 1})",
        f"({rounded}-{same}) // {unit}",
        f"(0*{rounded} + x) // {unit}",
        f"(x**2-x*x+bias)//{unit}",
        f"x // (({unit}))", f"x // +{unit}", f"x // ({unit} + 0)",
        f"y + {rounded}", f"(y-y+x)//{unit}", f"0*{same} + y",
        f"{rounded} + 0*y", f"{rounded} * (y-y)",
    ))

    # Alternate which mode is visited first for each identical pair.
    for index, source in enumerate(fragments):
        first = bool(index % 2)
        yield source, params.copy(), first
        yield source, params.copy(), not first
