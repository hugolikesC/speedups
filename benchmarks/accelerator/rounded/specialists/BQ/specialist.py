"""Opacity-weighted squared drift of the stepping stone."""


def solve(n, a, b, d, c):
    # The generated initial phase is below one change. Step = h * pan
    # for a nominal hold of h frames, with 2 <= h <= 5.
    if n <= 1:
        return 0
    freq = a // 1001
    h = d // (1000 * freq)
    phase = b // freq
    runs, tail = divmod(n, h)
    blocks = runs // 1000
    if blocks:
        # Sums of j, j^2 and j^3 for j from 1 through blocks.
        s1 = blocks * (blocks + 1) // 2
        s2 = s1 * (2 * blocks + 1) // 3
        fixed = 1000**2 * h * s2
        weighted = 1000**2 * h * s1 * s1

    total = 0
    for r in range(min(h, n)):
        # At frame h*i+r the change count is i+(i+offset)//1000.
        # Remove a possible whole block from the starting phase.
        offset = (1001 * r + phase) // h
        e = -r
        if offset >= 1000:
            offset -= 1000
            e += h
        count = runs + (r < tail)
        shift = 2 * (r + 1) - h
        # W(k) = k*(h*k+shift) doubles the first k opacity weights.
        weight = count * (h * count + shift)
        end = e + h * blocks
        total += weight * end * end

        if blocks:
            # At L=1000*j-offset the squared error changes by
            # h*(2*e-h+2*h*j). Remove that increment from the prefix.
            # Expand W(L) in j to sum both W(L) and j*W(L) at once.
            linear = 1000 * (shift - 2 * h * offset)
            constant = offset * (h * offset - shift)
            w = fixed + linear * s1 + constant * blocks
            jw = weighted + linear * s2 + constant * s1
            total -= h * ((2 * e - h) * w + 2 * h * jw)

        # Each residue can have at most one additional rise.
        cut = 1000 * (blocks + 1) - offset
        if cut < count:
            total += h * (2 * end + h) * (weight - cut * (h * cut + shift))
    return (total // 2) * c[3]
