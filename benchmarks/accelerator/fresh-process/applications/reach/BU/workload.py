"""Synthetic import questions for a layered source tree."""

from random import Random


def _layers(rng, n):
    ids = list(range(n))
    rng.shuffle(ids)
    layers = [(ids[0],)]
    # Put more modules in the middle service layers than at either edge.
    weights = (2, 3, 5, 7, 8, 8, 6, 4)[:n - 1]
    spare = n - 1 - len(weights)
    total = sum(weights)
    used, start = 0, 1
    for level, weight in enumerate(weights, 1):
        used += weight
        stop = 1 + level + spare * used // total
        layers.append(tuple(ids[start:stop]))
        start = stop
    return layers


def generate(seed, n, q):
    if n == 1:
        return ((),), ((0, 0),) * q

    rng = Random(seed)
    layers = _layers(rng, n)
    graph = [()] * n
    downward = [()] * n
    for lower, upper in zip(layers, layers[1:]):
        for pos, module in enumerate(upper):
            # Nearby slots represent related packages in neighboring layers.
            base = pos * len(lower) // len(upper)
            imports = [lower[base]]
            for _ in range(rng.randrange(5)):
                if rng.randrange(4):
                    slot = rng.randrange(max(0, base - 4), min(len(lower), base + 5))
                    other = lower[slot]
                else:
                    other = rng.choice(lower)
                if other not in imports:
                    imports.append(other)
            downward[module] = tuple(imports)

            # A pair of neighboring modules can import one another.
            peer = pos ^ 1
            if peer < len(upper) and rng.randrange(4) == 0:
                imports.append(upper[peer])
            rng.shuffle(imports)
            graph[module] = tuple(imports)

    requests = []
    depth = len(layers) - 1
    for i in range(q):
        # Direct edge, upward audit, import chain, or another possible target.
        kind = i % 4
        first_layer = 1 if kind == 0 else min(3, depth)
        high = rng.randint(first_layer, depth)
        source = rng.choice(layers[high])
        if kind == 0:
            target = rng.choice(graph[source])
        elif kind == 2:
            hops = rng.randrange(2, high) if high > 2 else high
            target = source
            for _ in range(hops):
                target = rng.choice(downward[target])
        else:
            low = rng.randrange(1, high) if high > 1 else 0
            target = rng.choice(layers[low])
            if kind == 1:
                source, target = target, source
        requests.append((source, target))
    rng.shuffle(requests)
    return tuple(graph), tuple(requests)
