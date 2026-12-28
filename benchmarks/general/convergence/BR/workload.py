"""Reconstruct aggregate tram occupancy from ordered ticket validations."""

from random import Random


_CAPACITY = 192
_LABEL = "Tram occupancy from ticket taps"


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    capacity = _CAPACITY
    table = (bytes(max(0, s - 1) for s in range(capacity + 1)),
             bytes(min(capacity, s + 1) for s in range(capacity + 1)))

    # Sample distinct opening estimates, including nearly empty and full cars.
    starts = [0, 1, 2, capacity - 2, capacity - 1, capacity]
    pool = list(range(3, capacity - 2))
    for _ in range(90):
        starts.append(pool.pop(draw(len(pool))))

    histories = []
    while starts:
        initial = starts.pop(draw(len(starts)))
        onboard = min(capacity, max(0, initial + draw(17) - 8))
        length = 512 + draw(1025)
        taps = bytearray()
        while len(taps) < length:
            volume = 1 + draw(16) if draw(5) else 20 + draw(37)
            # Alight first. Choose among splits that keep the physical
            # passenger count feasible at both ends of this stop.
            least = max(0, (onboard + volume - capacity + 1) // 2)
            most = min(onboard, volume)
            leaving = least + draw(most - least + 1)
            entering = volume - leaving
            taps.extend(b"\x00" * leaving)
            taps.extend(b"\x01" * entering)
            onboard += entering - leaving
        histories.append((initial, bytes(taps[:length])))
    return {_LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Skip order-independent stretches and replay possible clipping exactly."""
    capacity = len(table[0]) - 1
    answers = []
    for state, taps in histories:
        size = len(taps)
        i = 0
        while i < size:
            margin = min(state, capacity - state)
            if margin >= 32:
                # Even a completely one-sided block can only reach a bound.
                end = min(i + margin, size)
                state += 2 * taps.count(1, i, end) - (end - i)
            else:
                if margin == 0:
                    # Outward taps cannot move a counter already at that bound.
                    i = taps.find(1 if state == 0 else 0, i)
                    if i < 0:
                        break
                end = i + 64
                for event in taps[i:end]:
                    state = table[event][state]
            i = end
        answers.append(state)
    return tuple(answers)
