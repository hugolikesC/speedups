"""A comparison rounds one side but leaves the other as a plain polynomial."""

from random import Random


def cases(seed):
    rng = Random(seed)
    for op, plain in (
        ("<", "cut"),
        ("<=", "x + cut"),
        ("==", "cut - x"),
        ("!=", "2*x - cut"),
        (">=", "x**2 - cut"),
        (">", "(x - cut)**2"),
    ):
        step = rng.randint(1, 7)
        params = {
            "n": rng.randint(16, 48),
            "cut": rng.randint(2, 9),
            "step": rng.choice((-step, step)),
            "start": rng.randint(-12, 12),
            "size": 2 * step + 1,
        }
        rounded = "((step*x + start)//size)"
        for left, right in ((rounded, plain), (plain, rounded)):
            guard = f"{left} {op} {right}"
            yield f"sum(x + 1 for x in range(n) if {guard})", params.copy()
            yield f"sum(x + 1 if {guard} else 0 for x in range(n))", params.copy()
