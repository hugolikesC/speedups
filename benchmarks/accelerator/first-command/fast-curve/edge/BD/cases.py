"""Equality at the only index or at two consecutive indices."""

import json


def cases():
    cap = 10**30

    def packet(n, expr):
        return json.dumps([n, expr], separators=(",", ":")).encode("ascii")

    # The only index is the double root of -cap*x².
    double = packet(1, ["if", "==", -cap, 0, 0, -1000000, 1000000])

    # The root at one is excluded. At zero the charge is 0 - 13.
    outside = b' [1,\n ["if", "==", 0, 1, -1, 900, ["-", "x", 13]]]\n'

    # Both indices solve cap*x*(x-1) = 0. The charges are -8 and 9.
    both = packet(2, ["if", "==", cap, -cap, 0, ["-", ["*", 17, "x"], 8], 777])

    # At zero the polynomial vanishes. At one the large terms leave
    # exactly one, so the second charge is the negative product.
    almost = packet(2, ["if", "==", cap, 1 - cap, 0, 7, ["*", -1000000, 1000000]])

    # The leading coefficient exceeds the magnitude limit by one.
    excess = packet(1, ["if", "==", -cap - 1, 0, 0, -1000000, 1000000])

    # Both indices match, but the conditional still needs a false arm.
    missing = packet(2, ["if", "==", 1, -1, 0, 19])

    return (("double", double, -1000000), ("outside", outside, -13),
            ("both", both, 1), ("almost", almost, 7 - 10**12),
            ("excess", excess, None), ("missing", missing, None))
