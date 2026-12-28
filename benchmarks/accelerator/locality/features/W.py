"""True means most sampled first and last hours in the two booking diaries
survive adjacent revisions. False means less evidence of reuse. A rewrite
confined to the middle can leave every sampled hour unchanged.
"""


def group(payload):
    frames = payload[1]
    matches = windows = 0
    for i in range(1, len(frames), max(1, (len(frames) + 2) // 3)):
        for old, new in zip(frames[i - 1], frames[i]):
            matches += old[:60] == new[:60]
            matches += old[-60:] == new[-60:]
            windows += 2
    return 2 * matches > windows
