"""True means the first edit preserves a majority of both the old and new
render queue, giving the scanner material to reuse. False means less overlap
or no edit. Later edits may replace entire reels even after a small first trim.
"""


def group(payload):
    initial, frames = payload
    if not frames:
        return False
    lane, start, end, patch, _ = frames[0]
    removed = end - start
    kept = len(initial[lane]) - removed
    return kept > removed and kept > len(patch)
