"""Count occupied space-days for an alternating row of market stalls.

The daily stall counts form an arithmetic progression. Pair each large
stall with the small stall just before it. An odd count leaves one extra
small stall. Since the row grows by one each day, every two days include
one odd count. When the number of days is odd, the last count has the
same parity as the opening count.

Subtracting the extra small stalls from the total stall-days leaves twice
the number of pairs summed across all days. This takes a fixed number of
integer operations.
"""


def total(days, opening_stalls, small_spaces, large_spaces):
    if days <= 0:
        return 0
    stall_days = days * (2 * opening_stalls + days - 1) // 2
    extra_small = (days + opening_stalls % 2) // 2
    pair_days = (stall_days - extra_small) // 2
    return pair_days * (small_spaces + large_spaces) + extra_small * small_spaces
