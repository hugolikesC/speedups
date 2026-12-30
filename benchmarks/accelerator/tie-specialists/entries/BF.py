from collections import defaultdict
from operator import itemgetter

TITLE = "Stable frame ordering within render batches"
IDEA = (
    "Collect jobs by batch in arrival order, then visit batches in ascending order "
    "and stably sort only the needed groups by frame, ignoring the eye on ties. "
    "Many singleton batches can make the extra lists costly."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)

    batches = defaultdict(list)
    for job in rows:
        batches[job[0]].append(job)

    frame = itemgetter(1)
    ordered = []
    for batch in sorted(batches):
        jobs = batches[batch]
        if len(jobs) > 1:
            jobs.sort(key=frame)
        if limit is not None and len(ordered) + len(jobs) >= limit:
            ordered.extend(jobs[:limit - len(ordered)])
            break
        ordered.extend(jobs)
    return tuple(ordered)
