"""Exact silent PCM byte total for the three-clip duration grid."""


def solve(bounds, expr):
    n = bounds[0][0]
    # At length k, each track lacks k * (0 + ... + k-1) intervals
    # across all pairs. Sum this over k from 1 through n for one track.
    intervals = n * (n * n - 1) * (3 * n + 2) // 24
    return intervals * (expr[1][1] + expr[2][1])
