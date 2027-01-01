"""Count page checks for two growing formats of a synthetic image archive.

Snapshot x contains x fixed-width image records. The current format has a
large directory in its header. The alternative omits that directory and
adds one to three 16-bit fields per record instead. Records can straddle
pages. Each file needs its byte length divided by 2 MiB, rounded up. The
line offsets include one page minus one byte so floor division is exact.

At each snapshot a simulator checks every entry of each current page map.
There are y entries per map, one for each allocated page. Only if the
alternative would free space at page granularity does the simulator plan
an in-place conversion. It then probes every ordered pair of distinct
current slots as a possible source and destination, adding y*(y-1)
checks. The score counts checks across independent snapshots, including
unsuccessful probes. No conversion changes a later snapshot.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    page = 1 << 21
    header = rng.randint(page // 64, page // 8)
    directory = rng.randint(5 * page // 16, 7 * page // 16)
    width = rng.randrange(7 * page // 32 + 1, 9 * page // 32, 2)
    extra = 2 * rng.randint(1, 3)
    maps = rng.randint(1, 3)

    # Both widths are odd, so each byte remainder has period 2**21.
    # The current byte lead L = directory - extra*x changes sign at a
    # positive record count. For x < 1000 the alternative width p obeys
    # p < L < page - p. Just before the alternative allocates another
    # page, the current format is one page ahead. Just after, they tie.
    # Since p > 7*page/32 there are at least 218 such transitions.
    rounded = header + page - 1
    left = (width, rounded + directory, page)
    right = (width + extra, rounded, page)

    # The two costs are maps*y + y*(y-1) and maps*y.
    yes = (0, 0, maps - 1, 0, 0, 1, 0, 0, 0, 0)
    no = (0, 0, maps, 0, 0, 0, 0, 0, 0, 0)
    return n, left, ">", right, yes, no


def direct(n, left, rel, right, yes, no):
    """Count map entries and possible directed moves one snapshot at a time."""
    width, offset, page = left
    other_width, other_offset, other_page = right
    maps = no[2]
    checks = 0
    for x in range(n):
        current = (width * x + offset) // page
        proposed = (other_width * x + other_offset) // other_page
        checks += maps * current
        if current > proposed:
            checks += current * (current - 1)
    return checks
