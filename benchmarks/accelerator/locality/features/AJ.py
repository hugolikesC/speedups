"""True means most of the first four edits remove and insert less than
half the original loop timetable and update fewer than half its stations.
False means little evidence of reuse. Later bulk imports can reverse the pattern.
"""


def group(payload):
    setup, frames = payload
    sample = frames[:4]
    small = 0
    for route, begin, end, text, changes in sample:
        sheet, stops = setup[route]
        if 2 * max(end - begin, len(text)) < len(sheet) and 2 * len(changes) < len(stops):
            small += 1
    return 2 * small > len(sample)
