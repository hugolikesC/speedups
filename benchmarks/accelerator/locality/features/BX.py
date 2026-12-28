"""True means the first and last batches leave most render slots untouched
on average, so many ranking entries can persist. False means broader edits
or no batches. Busy middle batches can escape this sample.
"""


def group(payload):
    (_, jobs), batches = payload
    return bool(batches) and len(batches[0]) + len(batches[-1]) < len(jobs)
