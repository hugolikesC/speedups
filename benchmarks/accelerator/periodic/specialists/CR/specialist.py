"""Closed-form counters for the four-phase granule blending line."""


def advance(state, schedule, ticks):
    if not ticks:
        return state
    light, dark, mixer, receiver, bagged, balance, wait = state
    bulk, trim, light_tip, dark_tip = schedule
    a, b = bulk[0][-1], bulk[1][-1]
    if ticks == 1:
        return light + a, dark + b, mixer, receiver, bagged, balance, wait + light + dark

    # Feed to each hopper before and after the last dark top-up.
    light_feed = a + trim[0][-1]
    dark_trimmed = b + trim[1][-1]
    dark_feed = dark_trimmed + light_tip[1][-1]
    cycles, tail = divmod(ticks, 4)
    if cycles:
        preload, ratio = dark_tip[0][-1], dark_tip[5][1]

        # Only the first cycle sees the given carry-in. Every subsequent
        # opening pair is (preload, 0), even for signed starting values.
        opening_light = light + (cycles - 1) * preload
        moved_light = opening_light + cycles * light_feed
        moved_dark = dark + cycles * dark_feed
        moved = moved_light + moved_dark
        last_mix = moved if cycles == 1 else preload + light_feed + dark_feed

        # A fresh mix stays in the mixer until the next drain.
        bagged += receiver + mixer + moved - last_mix
        balance += ratio * moved_dark - moved_light
        wait += 3 * opening_light + 4 * dark + cycles * (
            a + b + light_feed + dark_trimmed + dark_feed
        )
        light, dark, mixer, receiver = preload, 0, last_mix, 0

    # Evaluate the requested prefix directly from its opening counters.
    if not tail:
        return light, dark, mixer, receiver, bagged, balance, wait
    opening = light + dark
    if tail == 1:
        return light + a, dark + b, mixer, receiver, bagged, balance, wait + opening
    wait += 2 * opening + a + b
    light += light_feed
    receiver += mixer
    if tail == 2:
        return light, dark + dark_trimmed, 0, receiver, bagged, balance, wait
    wait += light + dark + dark_trimmed
    return 0, dark + dark_feed, light, 0, bagged + receiver, balance, wait
