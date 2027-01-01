"""Long sign runs at the edges of atoms, powers and rounded expressions."""

from random import Random


def cases(seed):
    rng = Random(seed)
    params = {
        "x2": rng.randint(2, 9),
        "y_3": rng.randint(-12, -2),
        "xy": rng.randint(1, 7),
        "step7": rng.randint(3, 17),
        "two": 2,
        "limit": 10**15,
    }

    # Move the same signs inside and outside a squared atom. The minus
    # following a complete atom is binary, even when more signs follow.
    for size in (1, 2, 7, 15, 31, 32, 63, 64, 127, 128, 255, 300):
        gap = rng.choice(("", " ", "  "))
        signs = gap.join(rng.choice("+-") for _ in range(size))
        yield signs + "x**2", params.copy(), False
        yield "(" + signs + "x)**2", params.copy(), False
        yield "x-" + signs + "x2*y_3", params.copy(), False
        yield "2*" + signs + "(x-y)**3", params.copy(), True
        yield signs + "(x+1) y_3", params.copy(), True
        yield "1+" + signs, params.copy(), False

    # Exactly fill the token budget, including a missing final operand.
    for source in (
        "-" * 319 + "x",
        "+" * 319 + "y",
        "+-" * 160,
        "x" + "-" * 318 + "2",
        "(" * 159 + "-x" + ")" * 159,
        "-" * 317 + "x**2",
    ):
        yield source, {}, True

    # A name that starts with a coordinate still denotes a single atom.
    # Whitespace can separate atoms, but it cannot supply multiplication.
    for source in (
        "x2- -y_3", "xy", "x y", "x 2", "x2 y_3", "x2 + - y_3",
        "x2y_3", "y_3 + y", "1 2", "(+xy)3", "(-x2)**(two)",
        "-x**+2", "x**(-(-2))", "x**((3))", "-(x+y)**2",
        "(-x+y)**2", "+-00", "-0003", "--0", "+-1000000000000000",
        "-1000000000000001", "-limit-1+1", "limit- -1", "-(limit-limit)**3",
    ):
        yield source, params.copy(), True

    # A sign on the numerator acts before division. A sign on the entire
    # quotient acts afterwards. A signed divisor is outside the grammar.
    for source in (
        "-x//step7", "-(x//step7)", "(-x)//((step7))", "--x//step7",
        "x//+step7", "x//(-step7)", "x//--2", "x//(02)", "x//(2) 3",
        "-(x//step7)+x//step7", "(-x)//step7+x//step7",
        "(-(-x))//step7-(x//step7)", "-(x//step7)**2",
        "(-(x//step7))**2", "(-0*(x//step7))//2", "+-y", "--y_3",
    ):
        yield source, params.copy(), False
