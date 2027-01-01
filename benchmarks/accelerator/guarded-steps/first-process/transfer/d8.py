"""How many turns does a flywheel complete as constant drag brings it to rest?"""


def initial(seed):
    speed = 1000 + seed % 9000000
    drag = 1 + seed // 17 % 7
    phase = seed * 17 % 2000000000
    return speed, drag, phase, 0


def step(speed, drag, phase, turns):
    if speed > 0:
        after = speed - drag if speed > drag else 0
        phase += speed + after
        if phase >= 2000000000:
            phase -= 2000000000
            turns += 1
        speed = after
    return speed, drag, phase, turns


def control(state, ticks):
    speed, drag, phase, turns = state
    active = min(ticks, (speed + drag - 1) // drag)
    after = max(0, speed - active * drag)
    # Integrate the ramp with endpoint weights in half-nanoturns.
    travel = active * (2 * speed - (active - 1) * drag) - speed + after
    wraps, phase = divmod(phase + travel, 2000000000)
    return after, drag, phase, turns + wraps
