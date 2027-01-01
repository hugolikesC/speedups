"""Count overlapping clerk assignments in blocks of the slower desk.

Relative to the clerk needed in a block, the faster desk matches during
the first fast minutes of each turn. Its starting phase advances by
slow - fast per block because the required clerk advances too. One period
visits every multiple of the phase spacing exactly once.
"""

from math import gcd


def total(n, reception, mail, clerks):
    fast, slow = sorted((reception, mail))
    if fast == slow or n <= fast:
        return n

    turn = fast * clerks
    drift = slow - fast
    spacing = gcd(turn, drift)
    period = slow * (turn // spacing)
    periods, tail = divmod(n, period)

    # At minute offset t within the slow block, the phases across a period
    # cover all residues congruent to t modulo spacing. In [0, fast), each
    # residue occurs q times and the first r occur once more. The slow
    # block also has remainder r, since spacing divides slow - fast.
    q, r = divmod(fast, spacing)
    matches = periods * (slow * q + r * (slow // spacing + 1))

    # Sum only the residual blocks. Subtract the matched part already
    # past at the start of each block, including a truncated final block.
    phase = 0
    for start in range(0, tail, slow):
        width = min(slow, tail - start)
        laps, end = divmod(phase + width, turn)
        matches += laps * fast + min(end, fast) - min(phase, fast)
        phase = (phase + drift) % turn
    return matches
