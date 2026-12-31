"""Total foil length in millimetres for all accordion leaflet proofs."""


def solve(params):
    n = params["n"]
    pitch = params["pitch"]
    inset = params["inset"]
    # Factor the two Newton polynomials, sharing n and a denominator
    # of 60. The inset multiplies a count, not a panel index.
    offset = n + 3
    q = n * offset
    panels = pitch * (q + 2) * (12 * q + 3 * n + 29)
    marks = 15 * inset * offset * (q + 4)
    return n * (panels + marks) // 60
