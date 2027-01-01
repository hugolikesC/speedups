"""Each schedule has only one decision that varies where it is reached."""


def cases():
    # Every exceptional shift in either tariff belongs to the other half.
    early, late = ("+", "x", -30), ("*", 3, "x")
    for j in range(21):
        early = ("if", "!=", 0, 1, -21-j, early, 900+j)
        late = ("if", "==", 0, -1, j, -800-j, late)
    shifts = ("if", "<", 0, 1, -21, early, late)

    # Only the last lot earns a bonus. The decision there is +1
    # after cancellation of two terms close to the coefficient limit.
    count, scale = 100000, 10**25
    bonus = ("if", ">", 0, scale, 1-scale*(count-1), 625, -7)
    for j in range(11):
        bonus = ("if", "<=", 0, -1, -j, bonus, 93)
        bonus = ("if", ">=", 0, 1, -count-j, 81, bonus)

    # One calibration position changes the weight of an eighth moment.
    # Every secondary threshold is tested only at that position.
    size, mark = 10**15, 10**15-23
    weight = -4
    for j in range(10):
        weight = ("if", ">", 0, size, -size*(mark-j)+1, weight, 7)
        weight = ("if", "<", 0, size, -size*(mark+j)-1, weight, 8)
    factor = ("if", "==", 0, -size, size*mark, weight, 3)
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    moment = ("*", factor, ("*", fourth, fourth))

    # A half-integer never selects the obsolete pricing ladder.
    # The current tariff switches exactly at the central index.
    length = 10**12 + 39
    mid = length // 2
    old = square
    for j in range(1, 22):
        old = ("if", "<", 0, 1, -j*(length//22), old, ("+", "x", j))
    current = ("if", "<=", 0, -1, mid, ("-", "x", 13), ("-", -3, "x"))
    tariff = ("if", "!=", 0, 2, -2*mid-1, current, old)

    return (("shifts", 43, shifts), ("bonus", count, bonus),
            ("moment", size, moment), ("tariff", length, tariff))
