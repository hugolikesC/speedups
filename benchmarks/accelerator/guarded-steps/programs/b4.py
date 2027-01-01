"""How much freight waits when every fourth truck reserves half its space for economy shipments?"""


def initial(seed):
    express = seed % 7
    economy = seed // 7 % 11
    return (seed, seed // 77 % 4, express, economy, 0, 0, 0, express + economy)


def step(pulse, phase, express, economy, fast_sent, slow_sent, waiting, peak):
    pulse = (1664525 * pulse + 1013904223) % 4294967296
    express += pulse // 256 % 9
    economy += pulse // 65536 % 7
    slots = 5 + pulse // 8192 % 6

    reserved = 0
    if phase == 0:
        reserved = slots // 2
        if economy < reserved:
            reserved = economy
    fast = express if express <= slots - reserved else slots - reserved
    slow = economy if economy <= slots - fast else slots - fast
    fast_sent += fast
    slow_sent += slow
    express -= fast
    economy -= slow
    waiting += express + economy
    if express + economy > peak:
        peak = express + economy
    phase = (phase + 1) % 4
    return (pulse, phase, express, economy, fast_sent, slow_sent, waiting, peak)


def control(state, ticks):
    pulse, phase, express, economy, fast_sent, slow_sent, waiting, peak = state
    for _ in range(ticks):
        pulse = (1664525 * pulse + 1013904223) % 4294967296
        express += pulse // 256 % 9
        economy += pulse // 65536 % 7
        slots = 5 + pulse // 8192 % 6
        backlog = express + economy - slots
        if backlog <= 0:
            fast_sent += express
            slow_sent += economy
            express = economy = 0
        else:
            # Only the excess needs splitting. A reserved truck can still
            # take extra express shipments when economy demand is small.
            cap = slots if phase else (slots + 1) // 2
            left = express - cap
            if left < 0:
                left = 0
            elif left > backlog:
                left = backlog
            fast_sent += express - left
            slow_sent += economy - (backlog - left)
            express = left
            economy = backlog - left
            waiting += backlog
            if backlog > peak:
                peak = backlog
        phase = (phase + 1) % 4
    return (pulse, phase, express, economy, fast_sent, slow_sent, waiting, peak)
