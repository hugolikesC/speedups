"""Empty ranges and formula branches whose values cannot affect the sum."""

import json


def _request(n, expr):
    return json.dumps((n, expr), separators=(",", ":")).encode("ascii")


def cases():
    cap = 10**30

    def empty(a):
        hidden = ("if", ">=", a, cap, -cap, 1000000, -1000000)
        return _request(0, ("if", "<", 0, 1, 0, hidden, ("-", "x", 4)))

    square = ("*", "x", "x")
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    # Start with 15 nodes at depth 4. Each wrapper adds four nodes
    # and one level, reaching 95 nodes, depth 24 and degree eight.
    full = eighth
    for i in range(20):
        full = ("if", "<", 0, 1, -i, full, ("-", i, "x"))

    def cutoff(other):
        return _request(6, ("if", "<", 0, 1, -6, ("-", ("*", 2, "x"), 3), other))

    # Only x=4 enters the inner decision, where x!=4 must be false.
    inner = ("if", "!=", 0, 1, -4, eighth, -37)
    nested = ("if", "==", 1, -8, 16, inner, "x")
    return (
        # Empty ranges contribute zero after the whole tree is checked.
        ("empty", empty(-cap), 0),
        ("limits", _request(0, full), 0),
        ("cutoff", cutoff(eighth), 12),  # 2 times 15 minus 6 times 3.
        ("nested", _request(9, nested), -5),  # 36 minus 4 minus 37.
        # Change just the hidden coefficient magnitude, then in a separate
        # nonempty request raise the unused branch degree from eight to nine.
        ("coefficient", empty(-cap - 1), None),
        ("degree", cutoff(("*", eighth, "x")), None),
    )
