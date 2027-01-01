"""Exact tangencies with large positive quadratic coefficients."""

import json


def _request(n, expr):
    return json.dumps([n, expr], separators=(",", ":")).encode("ascii")


def cases():
    cap = 10**30
    # At zero the charge is -1000000. The remaining five sum to 3+4+5+6+7.
    origin = ["if", "<=", cap, 0, 0, -1000000, ["+", "x", 2]]

    # (cap/2)(x-1)^2 has linear coefficient -cap. The two charges are
    # 17 and -23. Include whitespace around the complete request.
    half = cap // 2
    pair = ["if", "!=", half, -cap, half, ["+", "x", 17], -23]

    # A(x-7)^2 is positive except at seven, replacing 7 by -21.
    n = 10**15
    a = cap // 49
    interior = ["if", ">", a, -14*a, 49*a, "x", ["*", -3, "x"]]

    # The last index alone contributes its eighth power. The preceding
    # 100000 indices each cost -4. The constant coefficient reaches cap.
    square = ["*", "x", "x"]
    fourth = ["*", square, square]
    last = ["if", "==", 10**20, -2*10**25, cap, ["*", fourth, fourth], -4]

    # Increase just the leading coefficient at zero, then separately
    # omit the last conditional's false branch while keeping valid JSON.
    over = ["if", "<=", cap + 1, 0, 0, -1000000, ["+", "x", 2]]
    return (
        ("origin", _request(6, origin), -999975),
        ("pair", b"\t " + _request(2, pair) + b"\r\n", -6),
        ("interior", _request(n, interior), n * (n - 1) // 2 - 28),
        ("last", _request(100001, last), 10**40 - 400000),
        ("over", _request(6, over), None),
        ("missing", _request(100001, last[:-1]), None),
    )
