"""Sum a rope shop invoice by counting lots that use each drum."""


def _stairs(count, shift, period):
    # Sum floor((i+shift)/period) for i below count and 0 <= shift < period.
    # Each rise at j*period adds one to the remaining positions.
    stop = count + shift
    rises = stop // period
    return rises * (2 * stop - period * (rises + 1)) // 2


def solve(n, a, b, d, expr, total):
    """Use short arithmetic progressions and the bounded closure window."""
    if not n:
        return 0
    _, (_, cutting, lift), (_, days, (_, standard, extra)) = expr
    cut, daily = cutting[1], standard[1]
    reserve, premium = -extra[5], extra[6][1]

    # Every lot uses drum one. The first lot fits on that drum exactly
    # or has space left over. Cutting increases by a sections each day.
    growth = a * (n - 1)
    bill = n * (daily + cut * (b - d + 1)) + cut * n * growth // 2
    high, rem = divmod(growth + b, d)
    if high > 1:
        # Number drums from the highest down. Drum high-i is used on
        # 1 + floor((rem + d*i)/a) days, counting back from the last.
        # Charge the first high-1 widths and add the premium to the
        # first high-reserve widths. Both sums start at the same end.
        normal = high - 1
        surplus = high - reserve if high > reserve else 0
        first = 1 + rem // a
        step, drift = divmod(d, a)
        pairs = (daily * normal * (normal - 1) +
                 premium * surplus * (surplus - 1)) // 2
        bill += first * (daily * normal + premium * surplus) + step * pairs

        if drift:
            # Growth is 1..4. A positive remainder at most half of a
            # divides a. A larger one is a-1, so reflect it to a unit rise.
            offset = rem % a
            if 2 * drift > a:
                bill += pairs
                sign, period, shift = -1, a, a - 1 - offset
            else:
                sign, period, shift = 1, a // drift, offset // drift
            bill += sign * daily * _stairs(normal, shift, period)
            if surplus:
                bill += sign * premium * _stairs(surplus, shift, period)

        if lift and high >= -lift[5]:
            # A single forklift fee per qualifying lot, regardless of storage.
            bill += lift[6] * (1 + (growth + b + lift[5] * d) // a)

    # The closure adds weights length, length-1, ..., 1 to the daily rates.
    # A shortened order drops the last few weights but keeps the reopening date.
    end = days[6][1] - 2
    start = -days[4] - end
    if n > start:
        length = end + 1 - start
        omit = end + 1 - n if n <= end else 0
        drums, phase = divmod(a * start + b, d)
        rate = daily * drums
        if drums > reserve:
            rate += premium * (drums - reserve)
        dropped = omit * (omit + 1)
        twice = rate * (length * (length + 1) - dropped)

        # Each newly needed drum raises the rate for a suffix of the window.
        # At most three rises occur in six dates because a/d is at most half.
        reach = a * (length - omit - 1)
        gap = d - phase
        while gap <= reach:
            remaining = length - (gap + a - 1) // a
            change = daily if drums < reserve else daily + premium
            twice += change * (remaining * (remaining + 1) - dropped)
            drums += 1
            gap += d
        bill += twice // 2
    return bill
