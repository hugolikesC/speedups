"""Chains with compatible neighboring tables and no end-to-end match."""


def _chain(label, roots, layers, goal, group=3, shared=False):
    # Each layer describes triples of weight, incoming key and outgoing key.
    # Rotate the actual columns so consecutive edges can use different fields.
    tables = (roots,)
    edges = ()
    previous = 1
    for parent, layer in enumerate(layers):
        incoming = 1 + (2 * parent) % 3
        outgoing = incoming if shared else 1 + incoming % 3
        edges += ((parent, previous, incoming),)
        table = tuple(
            (weight,) + tuple(
                left if i == incoming else right if i == outgoing else goal
                for i in (1, 2, 3)
            )
            for weight, left, right in layer
        )
        tables += (table,)
        previous = outgoing
    edges += ((len(layers), previous, 3),)
    tables += (((1, 0, 0, goal),),)
    return label, tables, edges, group


def cases():
    low, high = -(1 << 31), (1 << 31) - 1

    # Two different middle rows witness the two edges.
    split = ((1, 7, 7), (1, -2, -2))
    yield _chain("split_middle", ((1, 7, -2, 5),), (split,), -2)

    # The two tracks stay separate through the maximum depth.
    tracks = ((1, 13, 13), (-1, -8, -8))
    yield _chain("deep_tracks", ((2, 13, 0, -8),), (tracks,) * 10, -8, group=1)

    flip = ((-1, 0, 1), (1, 1, 0))
    yield _chain("odd_flips", ((1, 0, 1, 0),), (flip,) * 7, 0, group=2)

    repeated = ((1, 4, 4), (1, 4, 4), (-1, 3, 3))
    roots = ((1, 4, 4, 9), (-1, 4, 4, 9))
    yield _chain("duplicate_routes", roots, (repeated,) * 8, 3)

    # Each internal row has just one column serving both incident edges.
    extreme = ((1, low, low), (1, high, high))
    yield _chain("shared_extremes", ((1, low, high, 0),), (extreme,) * 8,
                 high, shared=True)

    # Routes can leave state 2, but no other state can enter it.
    directed = ((1, 0, 0), (1, 0, 1), (1, 1, 0), (1, 2, 1), (1, 2, 2))
    yield _chain("one_way_exit", ((1, 0, 2, -1),), (directed,) * 6, 2)

    hold = ((0, -9, -9), (1, 17, 17))
    detour = ((1, -9, 17), (-1, 17, -9))
    yield _chain("forced_detour", ((1, -9, 0, 17),),
                 (hold,) * 3 + (detour,) + (hold,) * 3, -9)

    # Eight rotations require starting at 2 to finish at 1.
    cycle = ((1, 0, 1), (1, 1, 2), (1, 2, 0))
    roots = ((low, 0, 2, high), (1, 1, 2, high), (2, 0, 2, low))
    yield _chain("rotating_groups", roots, (cycle,) * 8, 1)
