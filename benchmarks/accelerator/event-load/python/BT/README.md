# Counting time at each signed load

When intervals arrive in either time order and never overlap, their widths add directly. Otherwise a sweep combines signed changes at each boundary. The previous load covers the gap before that boundary. Equal times have no gap, so the order of simultaneous changes cannot create extra levels.

For n events and a horizon of at most 2n ticks, a difference array combines changes. For longer horizons, sorting integers with the time above a biased 21-bit change orders the endpoints.

A small array accumulates durations by load. Each entry stores the signed load above enough bits to hold the full horizon. A collision saves the old entry for sorting and starts a new one. Sorting and combining equal loads then gives exact totals. Frequent collisions cost extra space and sorting work. Even if every span collides, time is O(n log(n + 1)) and space is O(n + 1).
