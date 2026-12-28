"""True means most sampled pickup sheets recur from the previous frame,
even if reordered. False means limited or no observed reuse. Sampling the
first eight sheets at the first and last updates can miss churn in between."""


def group(payload):
    n = len(payload)
    updates = (1, n - 1) if n > 2 else range(1, n)
    kept = total = 0
    for i in updates:
        previous = payload[i - 1][:8]
        current = payload[i][:8]
        total += len(current)
        for sheet in current:
            kept += sheet in previous
    return 2 * kept > total
