"""Exact snow haul and boundary netting totals for a ski area."""


def solve_curve(data):
    n, (_, loads, trip) = data
    start, normal, crossing = -loads[4], loads[5], loads[6]
    stop, worn = -crossing[4], crossing[5]
    _, travel, gate_rule = trip
    first, increment = travel[1], travel[2][1]
    gate, delay = -gate_rule[4], gate_rule[5]

    # One trip per section, then one trip per section of the worn crossing.
    # The gate always lies between start and stop, including rounded ties.
    whole = n * first + increment * (n * (n - 1) // 2) + delay * (n - gate)
    length = stop - start
    middle = length * first + increment * (length * (start + stop - 1) // 2)
    middle += delay * (stop - gate)
    return normal * whole + (worn - normal) * middle


def solve_rounded(data):
    n, growth, offset, roll, c = data
    if not n:
        return 0

    # Charge the final lane's roll count everywhere. Each earlier lane
    # owes one fewer carry and join for every rise that follows it.
    last = (growth * (n - 1) + offset) // roll
    total = (c[0] + c[2] * last) * n + (c[1] + c[4] * last) * (n * (n - 1) // 2)
    initial, remainder = divmod(offset, roll)
    rises = last - initial
    if not rises:
        return total

    # Rise j starts at ceil((j*roll - remainder)/growth). Advancing j
    # by growth shifts that lane by roll, so there are at most 7 series.
    cuts = squares = 0
    for j in range(1, min(growth, rises) + 1):
        start = (j * roll - remainder + growth - 1) // growth
        count = 1 + (rises - j) // growth
        cuts += count * start
        squares += count * start * start
        if count > 1:
            # Sum start + k*roll and its square over this series.
            shift = roll * count * (count - 1) // 2
            cuts += shift
            squares += 2 * start * shift + shift * roll * (2 * count - 1) // 3

    # A rise at t removes the roll charge for indices 0 through t - 1.
    return total - c[2] * cuts - c[4] * ((squares - cuts) // 2)
