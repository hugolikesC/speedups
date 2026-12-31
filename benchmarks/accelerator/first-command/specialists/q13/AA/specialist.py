"""Participant metres for the catalogue of shuttle drill layouts."""


def solve(data):
    plans = data["plans"]
    bays = data["bays"]
    waves = data["waves"]
    if not plans or not bays or not waves:
        return 0

    walk = near_sum = far_sum = 0
    # At most 25 pairs cost no more fit tests than the suffix has steps.
    if len(plans) * len(bays) <= 25:
        for need, near, far, _ in plans:
            fitting = 0
            for depth, lanes, entrance, back in bays:
                if depth >= need:
                    fitting += lanes
                    walk += lanes * (entrance + back)
            near_sum += fitting * near
            far_sum += fitting * far
    else:
        # The largest bay is 35 m. Plans require at least 8 + 2 m.
        capacity = [0] * 36
        walking = [0] * 36
        for depth, lanes, entrance, back in bays:
            capacity[depth] += lanes
            walking[depth] += lanes * (entrance + back)
        available = capacity[35]
        distance = walking[35]
        for depth in range(34, 9, -1):
            available += capacity[depth]
            distance += walking[depth]
            capacity[depth] = available
            walking[depth] = distance
        for need, near, far, _ in plans:
            fitting = capacity[need]
            walk += walking[need]
            near_sum += fitting * near
            far_sum += fitting * far

    if not (walk or near_sum or far_sum):
        return 0

    participants = short_runs = long_runs = 0
    for runners, short, long, sets in waves:
        participants += runners
        groups = runners * sets
        short_runs += groups * short
        long_runs += groups * long
    return participants * walk + 2 * (short_runs * near_sum + long_runs * far_sum)
