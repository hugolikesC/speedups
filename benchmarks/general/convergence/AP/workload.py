"""Reconcile shared printer quotas under automatic credit-pack renewal."""

from random import Random


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # The state counts credits already consumed from the current pack.
    table = tuple(bytes((used + cost) % 100 for used in range(100))
                  for cost in (1, 5))
    histories = []
    for _ in range(24):
        initial = draw(100)
        target = 1500 + draw(1801)
        color_percent = 5 + draw(36)
        sides = bytearray()
        while len(sides) < target:
            # Close the export at a job boundary. Longer jobs include handouts.
            size = 1 + draw(8) if draw(10) else 9 + draw(32)
            if draw(100) < color_percent:
                sides.extend(b'\x01' * size)
            else:
                if size > 1 and draw(10) == 0:
                    sides.append(1)  # color cover
                    size -= 1
                sides.extend(b'\x00' * size)
        histories.append((initial, bytes(sides)))
    return {'shared-printer-credit-packs': (table, tuple(histories))}


def special(label, table, histories):
    """For fixed per-side charges, count the color surcharge once per side."""
    mono, color = table
    pack = len(mono)
    base = mono[0]
    extra = color[0] - base
    return tuple((initial + base * len(sides) + extra * sides.count(1)) % pack
                 for initial, sides in histories)
