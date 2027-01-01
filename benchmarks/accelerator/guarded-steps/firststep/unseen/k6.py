"""Allocate sampling slots to three instruments by earliest next deadline with fixed tie priority."""


def solve(seed, n):
    wa = 1 + seed % 47
    wb = 2 + seed // 47 % 53
    wc = 3 + seed // 2491 % 59
    a = 0
    b = 0
    c = 0
    for i in range(n):
        if (a + 1) * wb <= (b + 1) * wa and (a + 1) * wc <= (c + 1) * wa:
            a += 1
        elif (b + 1) * wc <= (c + 1) * wb:
            b += 1
        else:
            c += 1
    return a, b, c


def control(seed, n):
    wa = 1 + seed % 47
    wb = 2 + seed // 47 % 53
    wc = 3 + seed // 2491 % 59
    rate = wa + wb + wc
    # Count all deadlines through time n / rate. At most two slots remain.
    a = n * wa // rate
    b = n * wb // rate
    c = n * wc // rate
    for _ in range(n - a - b - c):
        ta = (a + 1) * wb * wc
        tb = (b + 1) * wa * wc
        tc = (c + 1) * wa * wb
        earliest = min(ta, tb, tc)
        if ta == earliest:
            a += 1
        elif tb == earliest:
            b += 1
        else:
            c += 1
    return a, b, c
