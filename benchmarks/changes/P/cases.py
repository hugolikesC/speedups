"""Two synthetic streams of independent resource quotes on changing snapshots."""
import itertools
from random import Random


def stock_quote(line, read):
    """Choose the largest single shipment. Prefer the requested item, then distance."""
    target, local = read("target/" + line), read("local/" + line)
    if type(target) is not int or type(local) is not int:
        return None
    need = target - local
    if need <= 0:
        return 0
    site, _, sku = line.partition("/")
    route = read("route/" + site)
    if type(route) is not str:
        return None
    urgent = read("urgent/" + line) == 1
    best, offer = 0, None
    for substitute in (False, True):
        item = read("alt/" + sku) if substitute else sku
        if type(item) is not str:
            break
        reserve = 0 if urgent else read("reserve/" + item)
        if type(reserve) is not int:
            continue
        for depot in route:
            cap = read("cap/" + depot)
            if type(cap) is not int or not 0 < cap <= 24:
                continue
            units = read("stock/" + depot + "/" + item)
            if type(units) is not int:
                continue
            fill = min(need, cap, units - reserve)
            if fill > best:
                best, offer = fill, f"{depot}/{item}/{fill}"
                if fill == need:
                    return offer
    return offer


def _stock(rng):
    depots = "ABCDE"
    sites = [str(i) for i in range(24)]
    products = [str(i) for i in range(48)]
    lines = [s + "/" + p for s in sites for p in products]
    rng.shuffle(lines)
    initial = {"cap/" + d: rng.randint(12, 24) for d in depots}
    for site in sites:
        initial["route/" + site] = "".join(rng.sample(depots, 2))
    for i, product in enumerate(products):
        initial["reserve/" + product] = rng.randint(2, 8)
        if rng.random() < 0.65:
            initial["alt/" + product] = products[i ^ 1]
        for depot in depots:
            initial["stock/" + depot + "/" + product] = rng.randint(0, 24)
    for line in lines:
        initial["target/" + line] = rng.randint(12, 36)
        initial["local/" + line] = rng.randint(0, 40)
        if rng.random() < 0.15:
            initial["urgent/" + line] = 1

    standing = lines[:96]
    frames = []
    for t in range(26):
        delta = {"local/" + line: rng.randint(0, 40) for line in rng.sample(standing, 10)}
        for _ in range(12):
            depot, product = rng.choice(depots), rng.choice(products)
            delta[f"stock/{depot}/{product}"] = rng.randint(0, 24)
        delta["urgent/" + rng.choice(standing)] = rng.choice((1, None))
        i = rng.randrange(len(products))
        delta["alt/" + products[i]] = rng.choice((products[i ^ 1], None))
        if t % 4 == 1:
            delta["route/" + rng.choice(sites)] = "".join(rng.sample(depots, 2))
        if t % 5 == 2:
            delta["cap/" + rng.choice(depots)] = rng.choice((0, 12, 24))
        pos = 96 + t * 40
        requests = standing + lines[pos:pos + 40]
        rng.shuffle(requests)
        frames.append((delta, requests))
    return "p-stock", stock_quote, initial, frames


def dock_quote(request, read):
    """Earliest feasible start, breaking ties by the compatible door order."""
    job = read(request)
    if type(job) is not bytes or len(job) != 5:
        return None
    site, chilled, start, length, slack = job
    doors = read(f"doors/{site}/{chilled}")
    if type(doors) is not bytes or not length or start + length + slack > 48:
        return None
    span = ((1 << length) - 1) << start
    offer = None
    for door in doors:
        busy = read(f"busy/{site}/{door}")
        if type(busy) is not int:
            continue
        for delay in range(slack + 1):
            if not busy & (span << delay):
                offer = f"{site}/{door}@{start + delay}"
                if delay == 0:
                    return offer
                slack = delay - 1  # Later doors must strictly improve the time.
                break
    return offer


def _booking(rng):
    # Sample without replacement so new IDs have distinct job requirements.
    shapes = itertools.product(range(8), range(2), range(40), range(1, 5), range(1, 6))
    arrivals = iter(rng.sample(list(shapes), 48 * 36))

    def calendar():
        # Alternate reservations and gaps on a 48-slot day.
        mask, t = 0, rng.randrange(4)
        while t < 48:
            length = min(48 - t, rng.randint(1, 4))
            mask |= ((1 << length) - 1) << t
            t += length + rng.randint(1, 4)
        return mask

    # Four regular loads have wider windows. Their arrival estimates can slip.
    pending = {f"pending/{site}": bytes((site, rng.randrange(2), rng.randrange(20),
                                        rng.randint(1, 4), 6))
               for site in rng.sample(range(8), 4)}
    standing = list(pending)
    initial = pending.copy()
    for site in range(8):
        initial[f"doors/{site}/0"] = bytes((0, 1, 2))
        initial[f"doors/{site}/1"] = bytes((2, 3))
    busy = {f"busy/{i}/{j}": calendar() for i in range(8) for j in range(4)}
    initial.update(busy)
    keys = list(busy)
    frames, expired, closed = [], [], None
    for wave in range(48):
        delta = dict.fromkeys(expired)
        if closed is not None:
            delta[closed] = busy[closed]
            closed = None
        for key in rng.sample(keys, 4):
            busy[key] ^= 1 << rng.randrange(48)
            delta[key] = busy[key]
        if wave % 6 == 4:
            closed = rng.choice(keys)
            delta[closed] = "maintenance"
        if wave % 4 == 3:
            key = standing[(wave // 4) % 4]
            site, chilled, start, length, slack = pending[key]
            start += rng.randint(2, 6)
            pending[key] = delta[key] = bytes((site, chilled, start, length, slack))
        fresh = [f"quote/{wave}/{i}" for i in range(36)]
        delta.update((key, bytes(next(arrivals))) for key in fresh)
        requests = standing + fresh
        rng.shuffle(requests)
        frames.append((delta, requests))
        expired = fresh
    return "p-booking", dock_quote, initial, frames


def cases(seed):
    """Yield shelf replenishment then dock bookings, each with a private RNG."""
    seeds = Random(seed)
    yield _stock(Random(seeds.getrandbits(64)))
    yield _booking(Random(seeds.getrandbits(64)))
