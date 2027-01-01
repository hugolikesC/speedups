"""Compare the heights of differently grouped rounded costs."""


def _chain(base, steps, right=False, shift=0):
    for i in range(steps):
        amount = (i + shift) % 7 + 1
        base = f"{amount}-({base})" if right else f"{base}-{amount}"
    return base


def _balanced(leaves):
    if leaves == 1:
        return "1"
    half = leaves // 2
    return f"({_balanced(half)}+{_balanced(leaves - half)})"


def examples():
    unit = "x//pack"
    bodies = [
        "5*((x+pack-1)//pack)",
        "(x - (x//pack))**3",
    ]
    # The first leaf of each subtraction chain is two levels tall.
    for height in (23, 24, 25):
        steps = height - 2
        bodies.append(_chain(unit, steps))
        bodies.append(_chain(unit, steps, right=True))
        bodies.append(f"({_chain('x', steps)})//pack")

        # Four equal-height branches, two products and a final sum.
        a, b, c, d = (_chain(unit, steps - 2, i % 2, i) for i in range(4))
        bodies.append(f"({a})*({b}) + ({c})*({d})")
        bodies.append(f"-({b})**(2)")
        # An exponent of zero eliminates the value but preserves its depth.
        bodies.append(f"({_chain(unit, steps - 1, right=True)})**0")

    # The left side has 45 nodes and height 23. Vary only the shallow
    # side to get 190, 191 and 192 nodes while keeping height 24.
    deep = _chain(unit, 21)
    for leaves, sign in ((72, "-"), (73, ""), (73, "-")):
        bodies.append(f"{deep} + {sign}{_balanced(leaves)}")

    jobs = [(f"sum({body} for x in range(n))", {"n": 48, "pack": 4})
            for body in bodies]
    # The full reader also allows parentheses around the generator.
    jobs.append(("sum((x//pack for x in range(n)))", {"n": 48, "pack": 4}))
    return tuple(jobs)
