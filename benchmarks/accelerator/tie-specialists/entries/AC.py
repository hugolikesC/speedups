TITLE = "Shared site ordering across pickup days"
IDEA = (
    "Each spelling points to five weekday lists shared by all spellings of the "
    "same normalized site, so one site sort serves every day. Mostly distinct "
    "sites leave many lists empty, so small jobs and short prefixes use day buckets."
)


def _by_day(rows, secondary, take):
    days = (None, [], [], [], [], [])
    for row in rows:
        days[row[0]].append(row)
    result = []
    for bucket in days[1:]:
        needed = take - len(result)
        if len(bucket) > 1:
            if needed == 1:
                result.append(min(bucket, key=secondary))
                break
            bucket.sort(key=secondary)
        if len(bucket) > needed:
            result.extend(bucket[:needed])
            break
        result.extend(bucket)
        if len(result) == take:
            break
    return tuple(result)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    take = n if limit is None else min(n, limit)
    if n <= 64 or take <= n // 5:
        return _by_day(rows, secondary, take)

    sites = {}
    spellings = {}
    lookup = spellings.get
    for row in rows:
        spelling = row[1]
        days = lookup(spelling)
        if days is None:
            name = secondary(row)
            days = sites.get(name)
            if days is None:
                days = sites[name] = (None, [], [], [], [], [])
            spellings[spelling] = days
        days[row[0]].append(row)

    ordered = [sites[name] for name in sorted(sites)]
    result = []
    for day in range(1, 6):
        for days in ordered:
            result.extend(days[day])
        if len(result) >= take:
            break
    return tuple(result)[:take]
