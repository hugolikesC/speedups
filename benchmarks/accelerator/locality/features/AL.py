"""True means most route patterns and most departures are untouched across three sampled revisions. False suggests less reuse or no second preview. A single platform rename can still change many signs."""


def group(payload):
    (_, _, routes, departures), frames = payload
    n = len(frames)
    if n < 2:
        return False
    patterns = trips = 0
    for i in (n // 4, n // 2, 3 * n // 4):
        patterns += len(frames[i][2])
        trips += len(frames[i][3])
    return 2 * patterns < 3 * len(routes) and 2 * trips < 3 * len(departures)
