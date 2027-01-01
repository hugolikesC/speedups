"""Rounded totals at the expression node, grouping and depth limits."""


def _balanced(terms):
    if len(terms) == 1:
        return terms[0]
    mid = len(terms) // 2
    return "(" + _balanced(terms[:mid]) + "+" + _balanced(terms[mid:]) + ")"


def examples():
    jobs = []

    def add(body, **params):
        jobs.append((f"sum({body} for x in range(n))", dict(n=48, **params)))

    # Fifteen eleven-node terms with their plus signs contribute 180.
    # With no parentheses, 191 is also the last body token count for
    # which the reader can skip counting grouping pairs.
    rates = [f"x//cap*{k}*rate*2*units" for k in range(1, 16)]
    for tail in ("x//cap*16*rate*-2", "x//cap*16*rate*2*units",
                 "x//cap*16*rate*2*-units", "x//cap*16*rate*2*units*3"):
        add("+".join(rates + [tail]), cap=7, rate=3, units=2)

    # Each balanced prefix contributes 184 nodes including the final plus.
    # Each set of four tails gives exactly 190, 191, 192 and 193 nodes.
    powers = [f"{k}*(x//4)**({k % 4})" for k in range(1, 24)]
    scaled = [f"({k}*x-{2*k})//{3*k}" for k in range(2, 25)]
    cancelled = [f"({k}*x-{k}*x)" for k in range(1, 24)]
    for head, end in ((powers, "(x//4)**(2)"), (scaled, "((x-2)//3)"),
                      (cancelled, "((x-2)//3)")):
        prefix = _balanced(head) + " + "
        for tail in ("-" + end, "x*" + end, "-x*" + end, "2*x*" + end):
            add(prefix + tail)

    # Keep the 191-node sum fixed and vary the number of grouping pairs.
    for pairs in (159, 160, 161, 162):
        terms = []
        for i, term in enumerate(rates + ["x//cap*16*rate*2*units"]):
            wraps = pairs // 16 + (i < pairs % 16)
            terms.append("(" * wraps + term + ")" * wraps)
        add("+".join(terms), cap=7, rate=3, units=2)

    # Move factors from the final term to the first. The 96 leaves stay
    # fixed while the depth increases from 23 to 26 under left association.
    for depth in range(23, 27):
        first = "x//cap" + "*rate" * (depth - 17)
        last = "*".join(["units"] * (27 - depth))
        add("+".join([first] + rates[:14] + [last]), cap=7, rate=3, units=2)
    return tuple(jobs)
