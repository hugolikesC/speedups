"""True suggests reuse when most of the first four follow-up previews repeat
the same nonempty train list with at most one field edit per four cards.
False suggests less reuse. A single shared route edit can change many cards.
"""


def group(payload):
    frames = payload[1]
    sample = frames[1:5]
    stable = 0
    for i, (changes, codes) in enumerate(sample):
        if codes and 4 * len(changes) <= len(codes) and codes == frames[i][1]:
            stable += 1
    return 2 * stable > len(sample)
