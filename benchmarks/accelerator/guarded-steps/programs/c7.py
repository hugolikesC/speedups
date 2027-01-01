"""How much waiting accumulates at a demand-responsive junction fed by two periodic traffic streams?"""


def initial(seed):
    return seed % 899, seed // 29 % 12, seed // 31 % 9, seed % 2, 1, 0, 0, 0


def step(phase, main, side, green, age, passed, waiting, switches):
    first = phase % 29
    second = phase % 31
    if first < 6 or first % 4 == 0:
        main += 1
    if second < 4 or second % 6 == 0:
        side += 1
    phase = (phase + 1) % 899
    if age == 0:
        age = 1
    elif green == 0:
        if main > 0:
            main -= 1
            passed += 1
        if side > 0 and age >= 6 and (main == 0 or side >= 10 or age >= 23):
            green = 1
            age = 0
            switches += 1
        elif age < 23:
            age += 1
    else:
        if side > 0:
            side -= 1
            passed += 1
        if main > 0 and age >= 6 and (side == 0 or main >= 10 or age >= 23):
            green = 0
            age = 0
            switches += 1
        elif age < 23:
            age += 1
    waiting += main + side
    return phase, main, side, green, age, passed, waiting, switches


def control(state, ticks):
    phase, main, side, green, age, passed, waiting, switches = state
    # Compare the queues at the same point in both arrival cycles.
    seen = {}
    while ticks:
        if ticks >= 899:
            key = main, side, green, age
            if key in seen:
                before, cars, delay, changes = seen[key]
                copies, ticks = divmod(ticks, before - ticks)
                passed += copies * (passed - cars)
                waiting += copies * (waiting - delay)
                switches += copies * (switches - changes)
                seen.clear()
            else:
                seen[key] = ticks, passed, waiting, switches
        run = min(ticks, 899)
        for i in range(phase, phase + run):
            a = i % 29
            b = i % 31
            if a < 6 or a % 4 == 0:
                main += 1
            if b < 4 or b % 6 == 0:
                side += 1
            if age:
                active, other = (side, main) if green else (main, side)
                if active:
                    active -= 1
                    passed += 1
                main, side = (other, active) if green else (active, other)
                if age >= 6 and other and (not active or other >= 10 or age == 23):
                    green = 1 - green
                    switches += 1
                    age = 0
                elif age < 23:
                    age += 1
            else:
                age = 1
            waiting += main + side
        phase = (phase + run) % 899
        ticks -= run
    return phase, main, side, green, age, passed, waiting, switches
