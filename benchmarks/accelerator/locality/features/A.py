"""True means at least two of three sampled trays keep their proof names,
sheet counts and pickup times across the middle update. False means less
evidence of reuse. Revised artwork can still change the press plan."""

def group(payload):
    mid = len(payload) // 2
    if not mid:
        return False
    old, new = payload[mid - 1][1], payload[mid][1]
    last = min(len(old), len(new)) - 1
    first_matches = old[0][1:] == new[0][1:]
    last_matches = old[last][1:] == new[last][1:]
    if first_matches == last_matches:
        return first_matches
    return old[last // 2][1:] == new[last // 2][1:]
