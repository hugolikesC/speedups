"""Total minutes beyond the scheduled allowance on airport shuttle trips.

Keep only late trips. Their combined delay is the sum of their durations
minus one allowance per late trip. The temporary list holds references to
those durations so the built-in sum can add them directly.
"""


def total(durations, allowance):
    late = [minutes for minutes in durations if minutes > allowance]
    return sum(late) - len(late) * allowance
