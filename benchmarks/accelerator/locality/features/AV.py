"""True means the first and last revisions each have fewer field writes
than half the shortlist size. Each write affects at most one exhibit.
False means this bound is unavailable. A rewritten guide can still
replace the whole shortlist even when no fields change.
"""


def group(payload):
    (k, catalogue), frames = payload
    size = min(k, len(catalogue))
    return (len(frames) > 1
            and 2 * len(frames[1][1]) < size
            and 2 * len(frames[-1][1]) < size)
