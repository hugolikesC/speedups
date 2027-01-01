"""How many pulses can an adaptive detector resolve before its recovery time hides another?"""


def initial(seed):
    return seed + 1, 0, 32, 0, 0, 0, 0


def step(stream, baseline, noise, recovery, counted, missed, peak):
    stream = (1664525 * stream + 1013904223) % 4294967296
    sample = stream % 129 - 64
    if stream // 65536 % 37 == 0:
        sample += 512 + stream % 128
    baseline += (sample - baseline) // 32
    gap = sample - baseline
    if gap < 0:
        gap = 0 - gap
    if gap > 6 * noise + 80:
        if recovery == 0:
            counted += 1
            recovery = 24
        else:
            missed += 1
            recovery -= 1
    elif recovery > 0:
        recovery -= 1
    noise += (gap - noise) // 16
    if gap > peak:
        peak = gap
    return stream, baseline, noise, recovery, counted, missed, peak


def control(state, ticks):
    stream, baseline, noise, recovery, counted, missed, peak = state
    for _ in range(ticks):
        stream = (1664525 * stream + 1013904223) % 4294967296
        sample = stream % 129 - 64
        if not (stream // 65536 % 37):
            sample += 512 + stream % 128
        baseline = (31 * baseline + sample) // 32
        gap = abs(sample - baseline)
        if recovery:
            recovery -= 1
            if gap > 6 * noise + 80:
                missed += 1
        elif gap > 6 * noise + 80:
            counted += 1
            recovery = 24
        noise = (15 * noise + gap) // 16
        if gap > peak:
            peak = gap
    return stream, baseline, noise, recovery, counted, missed, peak
