from collections import defaultdict
from heapq import nsmallest


TITLE = "District buckets with direct traffic count parsing"
IDEA = (
    "Group reports by district and add the two JSON integer fields in either "
    "order, skipping districts beyond the cutoff. If one district dominates "
    "a full report, grouping adds a pass and barely reduces the sort."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    if len(rows) < 2:
        return tuple(rows)

    def volume(row):
        try:
            # The two directional counts contribute equally to the total.
            _, first, last = row[3].split(":")
            return int(first.partition(",")[0]) + int(last.partition("}")[0])
        except ValueError:
            return secondary(row)

    districts = defaultdict(list)
    for row in rows:
        districts[row[0]].append(row)

    remaining = len(rows) if limit is None else min(limit, len(rows))
    result = []
    for district in sorted(districts):
        reports = districts[district]
        size = len(reports)
        if remaining * 8 < size:
            result.extend(nsmallest(remaining, reports, key=volume))
            break
        if size > 1:
            reports.sort(key=volume)
        if remaining < size:
            result.extend(reports[:remaining])
            break
        result.extend(reports)
        remaining -= size
        if not remaining:
            break
    return tuple(result)
