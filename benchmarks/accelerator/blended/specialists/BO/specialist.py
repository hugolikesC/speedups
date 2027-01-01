"""Sum independent bracket quotes by counting how many runs need each sheet.

With k kits and t test blanks, the shop needs ceil((a*k+t)/d) sheets.
The first sheet is always needed. Exactly u(j) = (d*j-t)//a runs fit
within j sheets, so sheet j+1 occurs in n-u(j) quotes when u(j) < n.
The missing counts satisfy u(j+a) = u(j)+d. One block of at most six
terms suffices for the whole price list and both discount thresholds.
"""


def _sheets(n, h, a, d, prefix):
    # Sum u(1) through u(h) over whole blocks and the remaining entries.
    # Each complete block raises the next block's entries by d.
    blocks, tail = divmod(h, a)
    missing = blocks * (2 * prefix[a] + d * (h + tail - a)) // 2
    return n * (h + 1) - missing - prefix[tail]


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    tests = b - d + 1 - a
    cut = expr[1][2]
    tier = expr[2][2]
    blanks = n * (a * (n + 1) + 2 * tests) // 2

    # The fixture changes the price of every blank, including test cuts.
    manual = -cut[5]
    if n <= manual:
        cost = blanks * cut[7]
    else:
        early = manual * (a * (manual + 1) + 2 * tests) // 2
        cost = blanks * cut[6] + early * (cut[7] - cut[6])

    # h is the number of sheets beyond the first in the largest run.
    h = (a * n + tests - 1) // d
    if not h:
        return cost + n * tier[7]

    width, remainder = divmod(d, a)
    if not remainder:
        # Since 0 < tests < a, u(j) = width*j - 1 in this case.
        sheets = (h + 1) * (2 * (n + 1) - width * h) // 2 - 1
    elif h <= a:
        # At most seven sheets, below the smallest bundle of eight.
        sheets = n * (h + 1)
        for j in range(1, h + 1):
            sheets -= (d * j - tests) // a
        return cost + sheets * tier[7]
    else:
        prefix = [0]
        for j in range(1, a):
            prefix.append(prefix[-1] + (d * j - tests) // a)
        prefix.append(prefix[-1] + d - 1)
        sheets = _sheets(n, h, a, d, prefix)

    # Each discount applies to the entire run. At most two price breaks
    # split the ordered quotes. Charge each prefix difference at its rate.
    charged = 0
    while isinstance(tier, tuple):
        j = -tier[5] - 1
        if h < j:
            return cost + (sheets - charged) * tier[7]
        if remainder:
            end = (d * j - tests) // a
            before = _sheets(end, j, a, d, prefix)
        else:
            before = width * j * (j + 1) // 2 - 1
        cost += (before - charged) * tier[7]
        charged = before
        tier = tier[6]
    return cost + (sheets - charged) * tier
