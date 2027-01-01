"""Price totals straddling the signed register promotion boundary."""


def cases():
    limit = 1 << 62
    root = 1 << 31
    rate = 1 << 19
    out = []
    for sign in (-1, 1):
        # The floor is one on just the final b positions. Both terms fit
        # individually and the last addition reaches sign*(limit + delta).
        n = (limit // rate) - 1
        cost = (sign*rate, 0, sign, 0, 0, 0, 0, 0, 0, 0)
        for delta in (-1, 0, 1):
            out.append((n, 1, rate + delta, n, cost))

        # The product n*b alone has magnitude limit-1, limit or limit+root.
        units = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)
        for n, load in ((root-1, root+1), (root, root), (root+1, root)):
            out.append((n, 0, sign*load, 1, units))

        # Two nearly maximal narrow terms reinforce or cancel in the count.
        n = 8193
        slope = (limit-1) // (n*(n-1)//2)
        offset = (limit-1) // n
        for direction in (-1, 1):
            out.append((n, sign*slope, direction*offset, 1, units))

        # After transposition the constant weight is sign*(n-1)^2.
        # The middle case multiplies two wide registers with a zero low limb
        # in the weight and exactly limit cells.
        weighted = (0, 0, 0, 0, 0, 0, 0, sign, 0, 0)
        for n in (2*root, 2*root+1, 2*root+2):
            out.append((n, 1, 0, 2, weighted))

    # The squared triangular number passes limit between these lengths.
    # The two cubic charges cancel after all intermediate promotions.
    cancellation = (0, 0, 0, 0, 0, 0, 1, 0, 0, -1)
    for n in (65536, 65537):
        out.append((n, 1, 0, 1, cancellation))
    return tuple(out)
