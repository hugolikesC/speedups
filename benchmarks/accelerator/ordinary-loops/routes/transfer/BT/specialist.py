"""Compute wire reserve from the contiguous run of settings and the kit.

The first cut uses the successor of the previous setting.
The supplied program advances by one index except at the last setting,
which jumps to the first kit piece. After the initial suffix, every full
kit consumes the same signed excess length. Subtract the excess for each
part, including any final partial kit, to get the change in reserve.
"""


def total(n, previous, extra, following):
    if n == 0:
        return 0

    first = following[previous]
    initial = len(extra) - first
    if n <= initial:
        return -sum(extra[first:first + n])

    restart = following[-1]
    cycles, tail = divmod(n - initial, len(extra) - restart)
    excess = sum(extra[first:]) + cycles * sum(extra[restart:])
    return -excess - sum(extra[restart:restart + tail])
