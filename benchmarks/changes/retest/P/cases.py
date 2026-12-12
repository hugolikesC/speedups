"""Synthetic performance probes and matched controls, separate from wrong answers."""
from random import Random


def bill(site, read):
    """Daily electricity cost in tariff units over 48 half-hour periods."""
    rates = read("contract/" + site)
    if rates is None:
        rates = read("spot")
    usage = read("load/" + site)
    if type(usage) is bytes and type(rates) is bytes:
        return sum(a * b for a, b in zip(usage, rates))
    return None


def tariffs(seed, neighbor=False):
    """Twenty sites migrate to contracts before a day of market price ticks."""
    rng = Random(seed)
    sites = list(map(str, range(20)))
    price = bytes(rng.randrange(5, 35) for _ in range(48))
    initial = {"spot": price, "near": price}
    for site in sites:
        initial["load/" + site] = bytes(rng.randrange(80) for _ in range(48))
    frames = [({}, sites.copy())]
    for site in sites:
        rates = bytes(rng.randrange(8, 25) for _ in range(48))
        frames.append(({"contract/" + site: rates}, sites.copy()))
    market = "near" if neighbor else "spot"
    for tick in range(1, 49):
        frames.append(({market: bytes(x + tick for x in price)}, sites.copy()))
    name = "p-neighbor" if neighbor else "p-tariffs"
    return name, bill, initial, frames


def wait_time(request, read):
    """Minutes for a new ticket or total minutes above target for a queue."""
    minutes = read(request)
    if type(minutes) is bytes:
        return sum(x - 30 for x in minutes if x > 30)
    return minutes


def tickets(seed, summaries_first=False):
    """Two desks, each showing six shift summaries and the four latest arrivals."""
    rng = Random(seed)
    initial, frames = {}, []
    desks = [[f"{desk}/queue/{i}" for i in range(6)] for desk in range(2)]
    for queues in desks:
        for q in queues:
            initial[q] = bytes(rng.randrange(90) for _ in range(200))
    for wave in range(32):
        delta, panel = {}, []
        for desk, queues in enumerate(desks):
            new = [f"{desk}/ticket/{wave}/{i}" for i in range(4)]
            delta.update((key, rng.randrange(90)) for key in new)
            # Highlight the lead ticket or show all four together below the summaries.
            panel.extend(queues + new if summaries_first else new[:1] + queues + new[1:])
        frames.append((delta, panel))
    name = "p-summaries" if summaries_first else "p-tickets"
    return name, wait_time, initial, frames


def reading(meter, read):
    """Use current throughput when connected, otherwise the previous shift mean."""
    live = read(meter)
    if type(live) is int:
        return live
    total = 0
    for minute in range(720):
        sample = read(f"prior/{meter}/{minute}")
        if type(sample) is int:
            total += sample
    return total // 720


def history(seed, older=False):
    """Three meters reconnect. Later edits correct a shift of minute records."""
    rng = Random(seed)
    meters = ["east", "west", "yard"]
    initial = {f"{shift}/{m}/{t}": rng.randrange(100)
               for shift in ("prior", "older") for m in meters for t in range(720)}
    frames = [({}, meters.copy())]
    for meter in meters:
        frames.append(({meter: rng.randrange(100)}, meters.copy()))
    shift = "older" if older else "prior"
    for minute in range(720):
        for meter in meters:
            key = f"{shift}/{meter}/{minute}"
            frames.append(({key: initial[key] + 1}, meters.copy()))
    return ("p-archive" if older else "p-history"), reading, initial, frames


def reporting(request, read):
    return wait_time(request, read) if read("ready") else None


def opening(seed, live=False):
    """A reporting dashboard opens either just before or just after import."""
    rng = Random(seed)
    ids = [f"queue/{i}" for i in range(12)]
    initial = {q: bytes(rng.randrange(90) for _ in range(200)) for q in ids}
    if live:
        initial["ready"] = 1
    frames = [({"heartbeat": tick}, ids.copy()) for tick in range(48)]
    frames[1][0]["ready"] = 1
    return ("p-live" if live else "p-opening"), reporting, initial, frames


def cases(seed):
    """The two principal cost witnesses, in the published workload format."""
    yield history(seed)
    yield tickets(seed)


def comparisons(seed):
    yield tariffs(seed)
    yield tariffs(seed, neighbor=True)
    yield tickets(seed)
    yield tickets(seed, summaries_first=True)
    yield history(seed)
    yield history(seed, older=True)
    yield opening(seed)
    yield opening(seed, live=True)
