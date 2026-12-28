"""True suggests familiar labels when at least half the sampled edits keep
the opening exhibit on that screen or no edits are sampled. False suggests
exhibit turnover. A familiar exhibit can still get new text on every edit.
"""


def group(payload):
    (_, opening), frames = payload
    same = total = 0
    for edits in frames[-3:]:
        for slot, _, exhibit, _ in edits[:2]:
            same += exhibit == opening[slot][2]
            total += 1
    return 2 * same >= total
