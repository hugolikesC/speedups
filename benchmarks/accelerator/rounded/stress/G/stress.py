"""Floor totals on both sides of an exact zero of the numerator."""


def cases():
    # At x=4 the rising sequence reaches its only zero.
    # Multiply -7,-5,-4,-2,0,1,3,5,6 by x squared minus two.
    rising = (9, 5, -20, 3, (0, 0, -2, 0, 0, 0, 0, 1, 0, 0))

    # The descending numerator vanishes at x=4, but x=3 also rounds to zero.
    # Weight the squares of 2,1,1,0,0,-1,-2,-2,-3,-3 by 3-x.
    falling = (10, -3, 12, 5, (0, 0, 0, 0, 0, 3, 0, 0, -1, 0))

    # Pair positions about x=2q. At even distances the two cubes cancel.
    # At distance 2k-1 they sum to (k-1)^3 - k^3 for k from 1 to q.
    q = 249999999999999
    paired = (4*q + 1, 1, -2*q, 2, (0, 0, 0, 0, 0, 0, 0, 0, 0, 1))

    # The falling line crosses zero at 41m. Charge (67x + 41y)^3.
    # Every 41 consecutive positions give b minus each remainder 0..40
    # because 67 and 41 are coprime. The final position contributes b^3.
    m = 300000000000
    b = 67 * 41 * m
    rates = (0, 0, 0, 0, 0, 0, 67**3, 3*67**2*41, 3*67*41**2, 41**3)
    grouped = (82*m + 1, -67, b, 41, rates)
    # Consecutive cubes sum by differencing squared triangular numbers.
    upper = b * (b + 1) // 2
    lower = (b - 41) * (b - 40) // 2
    amount = 2*m * (upper**2 - lower**2) + b**3

    return (("rising", rising, 729), ("falling", falling, -114),
            ("paired", paired, -(q**3)), ("grouped", grouped, amount))
