"""How much output does a bottling line deliver with batch changeovers and a deep clean every seventh batch?"""


def initial(seed):
    return (seed + 1, 7 + seed % 9, 48 + seed // 9 % 113, 0, 0, 0, 0)


def step(pulse, rate, left, pause, bottles, batches, idle):
    if pause > 0:
        pause -= 1
        idle += 1
    elif left > rate:
        left -= rate
        bottles += rate
    else:
        bottles += left
        batches += 1
        pulse = pulse * 48271 % 2147483647
        left = 48 + pulse // 4 % 113
        pause = 2 + pulse % 4
        if batches % 7 == 0:
            pause += 9
    return (pulse, rate, left, pause, bottles, batches, idle)


def control(state, ticks):
    pulse, rate, left, pause, bottles, batches, idle = state
    # Jump from one batch completion to the next, including any initial pause.
    while ticks:
        if ticks <= pause:
            idle += ticks
            pause -= ticks
            break
        ticks -= pause
        idle += pause
        pause = 0
        run = (left + rate - 1) // rate
        if ticks < run:
            made = ticks * rate
            bottles += made
            left -= made
            break
        ticks -= run
        batches += 1
        bottles += left
        pulse = pulse * 48271 % 2147483647
        left = 48 + pulse // 4 % 113
        pause = 2 + pulse % 4
        if batches % 7 == 0:
            pause += 9
    return (pulse, rate, left, pause, bottles, batches, idle)
