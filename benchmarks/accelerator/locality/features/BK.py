"""True suggests high reuse when at least two thirds of sampled catalogue
records stay identical in place across the first and last revisions.
False suggests limited reuse. Edits to staff notes can change the record
while leaving the public label untouched.
"""


def group(payload):
    frames = payload[1]
    if len(frames) < 2:
        return False
    first, second = frames[0], frames[1]
    prior, last = frames[-2], frames[-1]
    count = min(12, len(first))
    matches = 0
    for i in range(count):
        matches += first[i] == second[i]
        matches += prior[-1 - i] == last[-1 - i]
    return count > 0 and 3 * matches >= 4 * count
