"""Sum a rotating shuttle roster by the permutation of its three blocks."""


def advance(state, schedule, ticks):
    if not ticks:
        return state

    east, west, port, loads, empties, loaded_km, empty_km, train_km = state
    size = len(schedule)
    rounds, tail = divmod(ticks, size)

    # u, v and w sum the starting inventories across every complete roster.
    # east, west and port then hold the actual start of the partial roster.
    if rounds:
        a, b, c = east, west, port
        for step in schedule:
            if step[0][2]:
                a, c = c, a
            else:
                b, c = c, b

        if size & 1:
            # An odd number of swaps of three positions is a transposition.
            pairs, odd = divmod(rounds, 2)
            originals = pairs + odd
            u = originals * east + pairs * a
            v = originals * west + pairs * b
            w = originals * port + pairs * c
            if odd:
                east, west, port = a, b, c
        elif a == east and b == west:
            # The total is conserved, so the third coordinate is fixed too.
            u, v, w = rounds * east, rounds * west, rounds * port
        else:
            # Each position sees all three starting values in three rosters.
            triples, rest = divmod(rounds, 3)
            total = east + west + port
            u = v = w = triples * total
            if rest:
                u += east
                v += west
                w += port
                if rest == 1:
                    east, west, port = a, b, c
                else:
                    u += a
                    v += b
                    w += c
                    east, west, port = total - east - a, total - west - b, total - port - c
    else:
        u = v = w = 0

    # Add one more starting vector for the slots reached by the partial
    # roster. Swaps and all four car counters are linear in block sizes.
    prefix_km = 0
    if tail:
        u += east
        v += west
        w += port
        for step in schedule[:tail]:
            km = step[6][2]
            prefix_km += step[7][-1]
            empty_km += w * km
            if step[0][2]:
                east, port = port, east
                u, w = w, u
            else:
                west, port = port, west
                v, w = w, v
            loads += w
            loaded_km += w * km

    if rounds:
        # Subtract the partial roster at its stopping point before charging
        # the remaining slots to the complete rosters alone.
        if tail:
            u -= east
            v -= west
            w -= port
        full_km = prefix_km
        for step in schedule[tail:]:
            km = step[6][2]
            full_km += step[7][-1]
            empty_km += w * km
            if step[0][2]:
                u, w = w, u
            else:
                v, w = w, v
            loads += w
            loaded_km += w * km
        train_km += rounds * full_km

    # Each loaded car enters the port and each empty car leaves it.
    empties += (loads - state[3]) + state[2] - port
    return east, west, port, loads, empties, loaded_km, empty_km, train_km + prefix_km
