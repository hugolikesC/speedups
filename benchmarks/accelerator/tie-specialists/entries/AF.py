from collections import defaultdict
from itertools import chain, islice


TITLE = "Stable filament buckets with shared duration parsing"
IDEA = (
    "Within each filament, jobs with the same minutes token share a bucket, "
    "and different spellings of the same integer join that bucket in arrival order. "
    "Extra JSON fields require the full parser and can make the initial split wasted work."
)


def _buckets(rows, secondary):
    materials = defaultdict(list)
    for row in rows:
        materials[row[0]].append(row)

    for material in sorted(materials):
        jobs = materials[material]
        if len(jobs) == 1:
            yield jobs
            continue

        durations = defaultdict(list)
        tokens = {}
        for job in jobs:
            # The two numeric fields have four quotes around their names.
            fields = job[2].split('"', 5)
            if len(fields) == 5 and fields[1] == "minutes" and fields[3] == "grams":
                token = fields[2]
            elif len(fields) == 5 and fields[1] == "grams" and fields[3] == "minutes":
                token = fields[4]
            else:
                durations[secondary(job)].append(job)
                continue

            bucket = tokens.get(token)
            if bucket is None:
                minutes = int(token.strip(" :,}\t\r\n"))
                bucket = tokens[token] = durations[minutes]
            bucket.append(job)

        for minutes in sorted(durations):
            yield durations[minutes]


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if len(rows) < 2:
        return tuple(rows)
    ordered = chain.from_iterable(_buckets(rows, secondary))
    if limit is None or limit >= len(rows):
        return tuple(ordered)
    return tuple(islice(ordered, limit))
