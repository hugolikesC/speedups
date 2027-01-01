"""Sum orchard receipts by counting fresh lots back from the final harvest."""


def total(n, apples, minimum_grams, first_grams, gain, fresh_rate, juice_rate):
    if not n:
        return 0

    threshold = apples * minimum_grams
    last = first_grams + (n - 1) * gain
    if last < threshold:
        return n * (first_grams + last) * juice_rate // 2
    if first_grams >= threshold:
        return n * (first_grams + last) * fresh_rate // 2

    # The gain is positive. Count full backward steps that still meet the
    # threshold. The remainder is the first fresh lot's excess in grams.
    steps, excess = divmod(last - threshold, gain)
    fresh = steps + 1
    first_fresh = threshold + excess
    # Twice each grade's mass is its lot count times its two endpoints' sum.
    fresh_twice = fresh * (first_fresh + last)
    juice_twice = (n - fresh) * (first_grams + first_fresh - gain)
    return (fresh_twice * fresh_rate + juice_twice * juice_rate) // 2
