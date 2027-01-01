"""Right endpoints next to isolated decisions in integer sums."""

import json


def cases():
    def request(n, expression):
        return json.dumps([n, expression], separators=(",", ":")).encode("ascii")

    # (x - 62)(x - 64) is negative only at integer 63. The first
    # 63 terms cost -3 each. The next two add 63 squared and then -64.
    local = ["if", "<", 1, -126, 3968, ["*", "x", "x"],
             ["if", ">=", 0, 1, -64, ["-", 0, "x"], -3]]
    before = -3 * 63
    through = before + 63**2

    # At the length limit, the outer square vanishes just outside the sum.
    # The inner square vanishes on the last included index, its sole charge.
    end = 10**15
    last = end - 1
    inner = ["if", "==", 1, -2 * last, last**2, "x", 0]
    edge = ["if", "==", 1, -2 * end, end**2, -7, inner]

    # Change only the length or only the outer constant by one past its cap.
    excess = ["if", "==", 1, -2 * end, end**2 + 1, -7, inner]
    return (
        ("before", request(63, local), before),
        ("through", request(64, local), through),
        ("after", request(65, local), through - 64),
        ("maximum", request(end, edge), last),
        ("overlength", request(end + 1, edge), None),
        ("overcoefficient", request(end, excess), None),
    )
