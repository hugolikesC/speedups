"""Compare the two renderers by distance from the left pixel edge.

Let s = (width*x + phase) mod 25. Each s occurs at one index j in a
block of 25 lines and always costs 1+s³ on a mismatch. With preview unit
U, pitch p and initial position b, define

    loss = U*width - 25*p,   head = 25*b - U*phase.

Subtract the reference column in preview units at x = j + 25*k. The
remaining position is R_s - k*loss, where R_s = (s*U+head-j*loss)/25
is an integer. The columns agree exactly in [0,U). Thus every distance
has a single interval of agreeing blocks even on an enormous chart.

The fixed 25 distance classes fit in one integer with 40 bits per digit.
All arithmetic below is on counts of blocks. It never generates the
joint period or expands the cubic in x and the column number.
"""

# Mathematical digit patterns, from least significant to most significant.
# Dividing a first difference by radix-1 recovers the underlying sequence.
_MASK = (1 << 40) - 1
_ONES = ((1 << (25*40)) - 1) // _MASK
_DOWN = (_ONES - 25) // _MASK                         # 24, 23, ..., 0
_SQUARE = (2*_DOWN + _ONES - 25**2) // _MASK
_CUBE = (3*_SQUARE + 3*_DOWN + _ONES - 25**3) // _MASK
_WEIGHTS = _ONES + _CUBE
_INDEX = 24*_ONES - _DOWN                            # 0, 1, ..., 24
_HIGH = 13*40
_SHORT = _ONES >> _HIGH                              # distances 13..24
_TOP_INDEX = _INDEX >> _HIGH
_TOP_WEIGHTS = _WEIGHTS & ((1 << (12*40)) - 1)
_ALL = 25 + (24*25//2)**2
_TOP = 12 + (24*25//2)**2 - (12*13//2)**2


def _positive(diff, ones):
    # The caller adds 2**16 to every signed difference. Copy its sign
    # decision into the lower 16 bits, yielding max(difference, 0).
    return diff & (((diff >> 16) & ones) * 65535)


def solve(n, left, rel, right, yes, no, cubic, fourth):
    width, phase, _ = left
    if n < 2:
        return 1 + phase**3 if n and phase >= 13 else 0
    pitch, b, unit = right
    loss = width*unit - 25*pitch                      # 11, 17 or 23
    head = 25*b - phase*unit                         # 12.5 units less 0..24
    drift = (n-1)*loss
    blocks, tail = divmod(n, 25)

    # Until drift exceeds head no distance can be behind. Only s >= 13
    # can be ahead. Distance 13 is the first to stop being ahead.
    early = drift <= head
    unchanged = drift <= head - 12*unit
    if unchanged and tail <= 2:
        # Every complete block visits all distances. A short tail starts
        # again at the initial phase, so it needs no packed arithmetic.
        score = blocks * _TOP
        if tail and phase >= 13:
            score += 1 + phase**3
        if tail == 2:
            second = (phase + width) % 25
            if second >= 13:
                score += 1 + second**3
        return score
    ones, index = (_SHORT, _TOP_INDEX) if early else (_ONES, _INDEX)

    # j = inverse(width)*(s-phase) mod 25. The inverses are 3, 7, 4.
    # The raw digits are in 0..192. On that range floor(v/25) equals
    # floor(41*v/1024), since the upward error v/25600 is below 1/25.
    inv = pow(width, -1, 25)
    raw = inv*index + ((-phase*inv) % 25)*ones
    pos = raw - 25*(((41*raw) >> 10) & (7*ones))
    # Bit 5 of 31+tail-j is one exactly for j < tail.
    extra = ((((31+tail)*ones - pos) >> 5) & ones) if tail else 0
    if unchanged:
        return blocks*_TOP + (((extra*_TOP_WEIGHTS) >> (11*40)) & _MASK)

    # The numerator is divisible by 25 in every digit. To divide by
    # loss, use a rounded-up reciprocal scaled by 2**24. Each R_s is
    # below 1.5*2**18, so the induced error is < 1/23 <= 1/loss.
    # The product fits 40 bits and each exact quotient fits 16 bits.
    levels = (unit*index + head*ones - loss*pos) // 25
    reciprocal = ((1 << 24) - 1)//loss + 1
    high = levels if early else levels >> _HIGH
    starts = ((((high - unit*_SHORT)*reciprocal) >> 24) & (65535*_SHORT)) + _SHORT

    # For s >= 13, starts counts the initial blocks with R_s-k*loss >= U.
    # Clip it to the available blocks. Reversed weights make the central
    # product digit the dot product. Every digit is <= 65535 * _ALL < 2**40.
    if early:
        excess = _positive(starts + ((65536-blocks)*_SHORT) - extra, _SHORT)
        return (((starts-excess)*_TOP_WEIGHTS) >> (11*40)) & _MASK

    # All initial mismatches are now present. ends is the first block
    # for which the preview is behind, including the exact zero in agreement.
    ends = (((levels*reciprocal) >> 24) & (65535*_ONES)) + _ONES
    starts <<= _HIGH
    if (n-tail)*loss > head + 24*unit:
        # Past every interval. Count full cycles minus all agreements,
        # crediting the last partial block in the same dot product.
        saved = ends - starts - extra
        return blocks*_ALL - (((saved*_WEIGHTS) >> (24*40)) & _MASK)
    # Here blocks <= (head+24*unit)/(25*loss) < 36000, so every
    # count still fits the same 16-bit field as the two boundaries.
    behind = _positive((65536+blocks)*_ONES + extra - ends, _ONES)
    return (((starts+behind)*_WEIGHTS) >> (24*40)) & _MASK
