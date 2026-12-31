"""Exact invoice in cents for the depot's generated service layouts."""


def solve(params):
    n = params["n"]
    wash = params["wash"]
    cab = params["cab_fee"]
    if n <= 2:
        # Cab detailing takes priority and at least one wait is free.
        return n * (wash + cab)

    # A repeated root has even sum. Adjacent roots have odd sum.
    catering = 1 + (params["meal_b"] & 1)
    details = 2 * cab + catering * params["cafe_fee"]

    free = -params["wait_c"]
    if n <= free + 1:
        return n * wash + details

    # Extend the signed waiting charge to every position. Opposite
    # positions sum to n-1, so each pair has the same combined charge.
    # The cycle length is even, making this midpoint price exact.
    half_rate = (params["minutes"] // 2) * params["hold_rate"]
    midpoint = wash + (n - 1 - 2 * free) * half_rate
    # Cancel the artificial discounts at positions 0 through free-1.
    return n * midpoint + free * (free + 1) * half_rate + details
