"""How often does an audio noise gate open on a modulated test tone with a decaying peak detector?"""


def initial(seed):
    return seed % 256, 5 + seed // 17 % 27, seed // 7 % 1024, 0, 0, 0, 0


def step(carrier, rate, modulation, peak, hold, openings, kept):
    carrier = (carrier + rate) % 256
    modulation = (modulation + 3) % 1024
    amplitude = carrier if carrier < 128 else 255 - carrier
    gain = modulation if modulation < 512 else 1023 - modulation
    sample = amplitude * gain // 512
    peak -= 2
    if sample > peak:
        peak = sample
    if peak >= 70:
        if hold == 0:
            openings += 1
        hold = 24
    elif hold > 0:
        hold -= 1
    if hold > 0:
        kept += 1
    return carrier, rate, modulation, peak, hold, openings, kept


def _block(state, length):
    carrier, rate, modulation, peak, hold, openings, kept = state
    for _ in range(length):
        carrier = (carrier + rate) & 255
        modulation = (modulation + 3) & 1023
        wave = carrier if carrier < 128 else 255 - carrier
        gain = modulation if modulation < 512 else 1023 - modulation
        sample = wave * gain >> 9
        peak = peak - 2 if peak - 2 > sample else sample
        if peak >= 70:
            if not hold:
                openings += 1
            hold = 24
        elif hold:
            hold -= 1
        if hold:
            kept += 1
    return carrier, rate, modulation, peak, hold, openings, kept


def control(state, ticks):
    # Both inputs repeat every 1024 samples. A peak fades in at most 64
    # samples and a gate closes after another 24, so one full pass clears history.
    periods, tail = divmod(ticks, 1024)
    if periods < 2:
        return _block(state, ticks)
    first = _block(state, 1024)
    again = _block(first, 1024)
    opens = first[5] + (periods - 1) * (again[5] - first[5])
    kept = first[6] + (periods - 1) * (again[6] - first[6])
    return _block((*first[:5], opens, kept), tail)
