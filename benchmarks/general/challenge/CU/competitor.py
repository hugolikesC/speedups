"""Maintain triple results with occurrence lists and idempotent sparse writes."""

from itertools import compress
from operator import ne


def competitor(payload):
    kind, rows, frames = payload
    if not frames:
        return ()
    if not rows:
        return ((),) * len(frames)

    slots = range(len(frames[0]))
    n = len(slots)
    q, h, t = n // 4, n // 2, 3 * n // 4
    old = readers = None
    output = []
    for state in frames:
        if old == state:
            output.append(output[-1])
            continue

        # Scattered probes can justify a refill, never skipping a change.
        refill = old is None or (old[q] != state[q] and old[h] != state[h]
                                 and old[t] != state[t])
        if not refill:
            changed = list(compress(slots, map(ne, state, old)))
            refill = 3 * len(changed) >= n

        if not refill and readers is None:
            readers = [[] for _ in slots]
            for i, (a, b, c) in enumerate(rows):
                readers[a].append(i)
                readers[b].append(i)
                readers[c].append(i)
        if not refill:
            # Avoid writing a popular row repeatedly on a sparse fan-out.
            count = len(readers[changed[0]])
            if len(changed) > 1:
                count += sum(len(readers[j]) for j in changed[1:])
            refill = count >= len(rows)

        if refill:
            if kind == "openings":
                pairs = [v & (v >> 1) if isinstance(v, int) else 0 for v in state]
                values = [pairs[a] & pairs[b] & pairs[c] for a, b, c in rows]
            elif kind == "price":
                values = [(((state[a] * (10000 - state[b]) + 5000) // 10000)
                           * (10000 + state[c]) + 5000) // 10000 for a, b, c in rows]
            elif kind == "path":
                values = [f"/{state[a]}/{state[b]}/{state[c]}.html" for a, b, c in rows]
            else:
                raise ValueError(kind)
        elif kind == "openings":
            # Synchronize every projected input before touching a row.
            for j in changed:
                if readers[j]:
                    v = state[j]
                    pairs[j] = v & (v >> 1)
            for j in changed:
                for i in readers[j]:
                    a, b, c = rows[i]
                    values[i] = pairs[a] & pairs[b] & pairs[c]
        elif kind == "price":
            for j in changed:
                for i in readers[j]:
                    a, b, c = rows[i]
                    net = (state[a] * (10000 - state[b]) + 5000) // 10000
                    values[i] = (net * (10000 + state[c]) + 5000) // 10000
        else:
            for j in changed:
                for i in readers[j]:
                    a, b, c = rows[i]
                    values[i] = f"/{state[a]}/{state[b]}/{state[c]}.html"

        old = state
        output.append(tuple(values))
    return tuple(output)
