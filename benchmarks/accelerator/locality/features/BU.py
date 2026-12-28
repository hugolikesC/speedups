"""True suggests local edits when the first two queues share a nonempty
prefix or suffix of 64 jobs (the whole queue if shorter). False means
little evidence of reuse. A common opening shot can hide a large rewrite.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    old = frames[0][0]
    new = frames[1][0]
    return bool(old) and (old[:64] == new[:64] or old[-64:] == new[-64:])
