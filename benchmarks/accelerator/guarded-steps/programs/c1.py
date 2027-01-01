"""Which frame of a looping 30000/1001 fps clip is due after each 1024-sample block of 48 kHz audio?"""


def initial(seed):
    length = 72 + seed % 3529
    return seed // 11 % length, seed // 37 % 1001, 0, length


def step(frame, phase, loops, length):
    phase += 640
    if phase >= 1001:
        phase -= 1001
        frame += 1
        if frame == length:
            frame = 0
            loops += 1
    return frame, phase, loops, length


def control(state, ticks):
    frame, phase, loops, length = state
    advance, phase = divmod(phase + 640 * ticks, 1001)
    wraps, frame = divmod(frame + advance, length)
    return frame, phase, loops + wraps, length
