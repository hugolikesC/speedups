"""Pick proof numbers for the next review at a duplex print shop."""

import re
from operator import itemgetter
from random import Random


_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
_LINE = (
    r"(?m)^WAIT (J[0-9]{5}) v([0-9]{2}) signed v([0-9]{2}) "
    r"([1-9][0-9]{0,3}) copies ([1-9][0-9]{0,2}) pages?$"
)
_SLOTS = 3


def label():
    return "Print shop proof review by paper at risk"


def inputs(seed):
    """A week of revisions and a sequence of independent weekly boards."""
    rng = Random(seed)
    serial = rng.randrange(10000, 95000)

    def new_job():
        nonlocal serial
        serial += 1
        version = rng.choice((1, 1, 2, 2, 3, 4))
        signed = version if rng.randrange(4) == 0 else rng.randrange(version)
        copies = rng.choice((25, 50, 100, 125, 200, 250, 500, 750))
        pages = rng.choice((1, 2, 3, 4, 6, 8, 12, 16))
        return serial, version, signed, copies, pages

    def revise(job):
        number, version, signed, copies, pages = job
        if version == signed:
            return new_job()  # A released job leaves the proof queue.
        if rng.randrange(2):
            signed = version
        else:
            version += 1
        return number, version, signed, copies, pages

    def document(day, jobs):
        lines = [f"{day} pickups — duplex press"]
        for number, version, signed, copies, pages in jobs:
            status = "READY" if version == signed else "WAIT"
            unit = "page" if pages == 1 else "pages"
            lines.append(f"{status} J{number:05d} v{version:02d} signed v{signed:02d} "
                         f"{copies} copies {pages} {unit}")
        return "\n".join(lines)

    def snapshots(local):
        frames = []
        for i in range(28):
            if not local or i == 0:
                board = [[new_job() for _ in range(7)] for _ in _DAYS]
            else:
                jobs = rng.choice(board)
                pos = rng.randrange(len(jobs))
                jobs[pos] = revise(jobs[pos])
            frames.append(tuple(document(day, jobs) for day, jobs in zip(_DAYS, board)))
        return tuple(frames)

    return {"local": snapshots(True), "turnover": snapshots(False)}


def _paper(captures):
    version, signed, copies, pages = map(int, captures)
    return copies * ((pages + 1) // 2), version - signed


def _priority(requirements):
    sheets, pending = requirements
    # Higher ream count first. A two-digit version gap cannot outweigh a ream.
    return 100 * ((sheets + 499) // 500) + pending


def direct(payload):
    pattern = re.compile(_LINE)
    by_priority = itemgetter(0)
    replies = []
    for documents in payload:
        jobs = [
            (_priority(_paper(m.group(2, 3, 4, 5))), doc, m)
            for doc, text in enumerate(documents)
            for m in pattern.finditer(text)
        ]
        jobs.sort(key=by_priority, reverse=True)
        replies.append(tuple((doc, m.span(2), m[1], m[2], m[3])
                             for _, doc, m in jobs[:_SLOTS]))
    return tuple(replies)


def integrated(engine, payload):
    search = engine.search(_LINE)
    estimates = engine.map(_paper).then(_priority)
    rankers = {}
    replies = []
    for documents in payload:
        locations = []
        records = []
        for doc, hits in enumerate(search.apply(documents)):
            for hit in hits:
                locations.append((doc, hit))
                records.append(hit.values[2:])

        count = min(_SLOTS, len(records))
        if not count:
            replies.append(())
            continue
        if count not in rankers:
            rankers[count] = estimates.top(count)
        positions = rankers[count].apply(tuple(records))
        winners = []
        for i in positions:
            doc, hit = locations[i]
            winners.append((doc, hit.spans[2], *hit.values[1:4]))
        replies.append(tuple(winners))
    return tuple(replies)
