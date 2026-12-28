"""Find the first uploaded pallet scan for a warehouse transfer."""

from random import Random


def project(row):
    # Only a receiving scanner in local-first mode puts the origin second.
    origin = row[4] if row[1] and row[2] else row[3]
    return origin * 10000 + row[5]


def special(rows, requests):
    first = {}
    remember = first.setdefault
    for i, row in enumerate(rows):
        origin = row[3 + (row[1] & row[2])]
        remember(origin * 10000 + row[5], i)
    lookup = first.get
    return tuple(lookup(ticket, -1) for ticket in requests)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def shuffled(seq):
        result = list(seq)
        for i in range(len(result)-1, 0, -1):
            j = pick(i+1)
            result[i], result[j] = result[j], result[i]
        return result

    # One shipping and one receiving handheld at each site.
    modes = shuffled([0, 1]*4) + shuffled([0, 1]*4)
    batches = [[] for _ in modes]
    shipped, planned, last = [], [], []
    for site in range(8):
        origin = 11 + site
        loaded = 22 + pick(5)
        delivered = loaded - (6 + pick(3))
        last.append(loaded + 2)
        planned.extend(((origin, loaded+1), (origin, loaded+2)))
        for slip in range(1, loaded+1):
            shipped.append((origin, slip))
            partner = (site + 1 + pick(7)) % 8
            dest = 11 + partner
            inbound = 8 + partner
            mode = modes[inbound]
            a, b = (dest, origin) if mode else (origin, dest)
            for pallet in range(1, 3 + pick(2)):
                units = 12 + pick(61)
                batches[site].append((site, 0, modes[site], origin, dest,
                                      slip, pallet, units))
                if slip <= delivered:
                    batches[inbound].append((inbound, 1, mode, a, b,
                                             slip, pallet, units))

    order = shuffled(range(16))
    rows = tuple(row for device in order for row in batches[device])
    # A manifest review also includes slips awaiting their first scan.
    review = shuffled(shipped)[:45] + shuffled(planned)[:3]
    wanted = tuple(10000*s + t for s, t in shuffled(review))

    # Reconcile the latest slips at two sites before their shipping logs arrive.
    delayed = shuffled(range(8))[:2]
    partial = tuple(row for device in order if device not in delayed
                    for row in batches[device])
    recent = tuple((11+s)*10000 + t for s in delayed
                   for t in range(last[s], last[s]-12, -1))
    return {"ordinary": (rows, wanted), "adverse": (partial, recent)}
