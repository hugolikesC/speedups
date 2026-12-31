"""Litres delivered by orchard irrigation stations in fixed time slots."""


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid station workload size")

    # A fixed integer recurrence gives one draw per call, regardless of limit.
    sample = 1 + (seed * 104729 + 97) % 2147483646

    def draw(limit):
        nonlocal sample
        sample = 48271 * sample % 2147483647
        return sample * limit // 2147483647

    successors = []
    litres = []
    stations = []
    while len(successors) < n:
        offset = len(successors)
        remaining = n - offset
        zones = min(3 + draw(10), max(1, remaining // 8))
        levels = min(16 + draw(33) + draw(49), remaining // zones)
        capacity = levels - 1
        stations.append((offset, zones, capacity))

        # Volumes share a meter increment within a station. Every zone can get
        # its full pulse at least when the tank starts the slot full.
        unit = 10 * (1 + draw(4))
        supply = 2 + draw(9)
        maximum = min(2 * supply + 1, capacity + supply)
        demand = [1 + draw(maximum) for _ in range(zones)]
        for stored in range(levels):
            available = stored + supply
            for zone, pulse in enumerate(demand):
                if available < pulse:
                    delivered = 0
                    following = zone
                else:
                    delivered = pulse
                    following = (zone + 1) % zones
                balance = min(capacity, available - delivered)
                successors.append(offset + balance * zones + following)
                litres.append(delivered * unit)

    # Compare the gauge reading with a lower and an upper estimate over the
    # same forecast window. Clipping at empty or full may repeat a request.
    requests = []
    low = horizon // 2
    while len(requests) < m:
        offset, zones, capacity = stations[draw(len(stations))]
        valve = draw(zones)
        gauge = draw(capacity + 1)
        tolerance = 1 + draw(capacity // 10 + 1)
        window = horizon if not requests else low + draw(horizon - low + 1)
        for level in (gauge, max(0, gauge - tolerance), min(capacity, gauge + tolerance)):
            requests.append((offset + level * zones + valve, window))
            if len(requests) == m:
                break
    return tuple(successors), tuple(litres), tuple(requests)


def direct(nxt, cost, queries):
    out = []
    append = out.append
    for state, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[state]
            state = nxt[state]
        append((state, total))
    return tuple(out)
