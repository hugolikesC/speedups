"""Check sample ages measured from the preceding input clock tick."""


def cases():
    # Give later outputs more weight. The last output at tick 40 has age zero.
    weighted = (
        "sum((x+1)*(step*x-lead-period*((x*step-lead)//period))**2 "
        "for x in range(n))"
    )
    forward = {"n": 7, "step": 7, "lead": 2, "period": 10}
    first = sum(i * (t % 10)**2 for i, t in enumerate(range(-2, 41, 7), 1))

    # Both factors use the same input sample. Substitution makes each
    # numerator 7*x-2, even though the second clock subtracts a tick per step.
    split = (
        "sum((step*x-lead-period*((step*x-lead)//period))"
        "*(step*x-lead-period*((start+delta*x-x)//period)) for x in range(n))"
    )
    pair = {"n": 4, "step": 7, "lead": 2, "period": 20, "start": -2, "delta": 8}
    second = sum((t % 20)**2 for t in (-2, 5, 12, 19))

    # Traverse the buffer backwards. Tick -44 lands on an input exactly.
    # Cubing the age gives extra weight to particularly stale samples.
    reverse = (
        "sum((origin-jump*x-period*((origin-x*jump)//period))**3 "
        "for x in range(n))"
    )
    backward = {"n": 10, "origin": 5, "jump": 7, "period": 11}
    third = sum((t % 11)**3 for t in range(5, -59, -7))

    # Slopes 7 and 6 happen to select the same four samples. They still
    # describe different rounded terms. The exponent must be literal even
    # when its parameter equals two. A quadratic clock is not affine even
    # when its extra term vanishes at both requested indices.
    other = {**pair, "delta": 7}
    exponent = weighted.replace("**2", "**power")
    curved = reverse.replace("origin-x*jump", "origin-x*jump+x*(x-1)")
    return (
        ("weighted tie", weighted, forward, first),
        ("regrouped age", split, pair, second),
        ("reverse playback", reverse, backward, third),
        ("two clock rates", split, other, None),
        ("variable exponent", exponent, {**forward, "power": 2}, None),
        ("curved clock", curved, {**backward, "n": 2}, None),
    )
