"""Price the tiles one decimal place at a time.

At place p, the stencil appears on exactly the labels p through n - 1.
This includes interior zeros and leaves tile zero blank. For rows and
dots, leading zeros contribute nothing. Write n = (10*h + d)*p + r.
There are h complete cycles of digits, then p copies of each digit
below d and r copies of d. The loop takes at most 15 steps for n <= 10**15
and none for an empty order or the blank tile alone.
"""


def total(n, stencil_fee, row_fee, dot_fee):
    # Digits 0 through 9 have 45 rows and 285 dots in total.
    cycle = 45 * row_fee + 285 * dot_fee
    high, tail, place = n, 0, 1
    result = 0
    while place < n:
        high, d = divmod(high, 10)
        # Sum k and k**2 for k from 0 through d - 1, priced in cents.
        below = d * (d - 1) * (3 * row_fee + (2 * d - 1) * dot_fee) // 6
        result += (n - place) * stencil_fee
        result += place * (high * cycle + below)
        result += tail * d * (row_fee + d * dot_fee)
        tail += place * d
        place *= 10
    return result
