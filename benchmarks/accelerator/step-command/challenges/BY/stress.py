"""Exact counter trajectories, with an analytic answer for every horizon."""

from math import comb


def _copy(slot, offset=0):
    return tuple(int(j == slot) for j in range(16)) + (offset,)


def _pipeline(ticks):
    state = tuple(37 * i - 301 for i in range(16))
    steps = tuple(((0,) * 16 + (-k,),) + tuple(_copy(i - 1, k) for i in range(1, 16))
                  for k in range(1, 17))

    def total(t):
        rounds, tail = divmod(t, 16)
        return 136 * rounds + tail * (tail + 1) // 2

    def counter(i):
        if ticks <= i:
            return state[i - ticks] + total(ticks)
        born = ticks - i
        initial = -((born - 1) % 16 + 1)
        return initial + total(ticks) - total(born)

    return "pipeline", state, steps, ticks, tuple(counter(i) for i in range(16))


def _reflection(ticks):
    state = tuple(1_000_000 - 43 * i for i in range(16))
    bias = tuple(1000 * (2 * i - 15) for i in range(16))
    reflect = tuple(tuple(-875_000 if i == j else 125_000 for j in range(16))
                    + (bias[i],) for i in range(16))
    reset = ((0,) * 17,) * 16
    cycles, tail = divmod(ticks, 3)
    base = (0,) * 16 if cycles else state
    # The dense linear part squares to 10**12 times the identity.
    if tail == 0:
        answer = base
    elif tail == 1:
        common = 125_000 * sum(base)
        answer = tuple(common - 1_000_000 * v + b for v, b in zip(base, bias))
    else:
        answer = tuple(10**12 * v - 999_999 * b for v, b in zip(base, bias))
    return "reflection", state, (reflect, reflect, reset), ticks, answer


def _ring(ticks):
    # Subtract each slot's fixed adjustment to expose a uniform rotating increment.
    adjustment = tuple(17 * i for i in range(16))
    level = tuple(5552 - (i - 4)**2 for i in range(16))
    state = tuple(a + b for a, b in zip(level, adjustment))
    step = tuple(_copy((i + 1) % 16, 10000 + adjustment[i] - adjustment[(i + 1) % 16])
                 for i in range(16))
    answer = tuple(level[(i + ticks) % 16] + 10000 * ticks + adjustment[i]
                   for i in range(16))
    return "ringmaximum", state, (step,), ticks, answer


def _lower(ticks):
    state = (-15711, 97)
    steps = (((0, 1, 0), (1, -1, 0)), ((1, 1, -20000), (1, 0, 0)))
    cycles, tail = divmod(ticks, 2)
    x = state[0] - 20000 * cycles
    answer = (97, x - 97) if tail else (x, 97)
    return "shearminimum", state, steps, ticks, answer


def _past(ticks):
    state = (11808,)
    steps = (((-1, 3000),), ((-1, 17000),), ((1, 16000),))
    cycles, tail = divmod(ticks, 3)
    x = 11808 + 30000 * cycles
    answer = ((x, 3000 - x, x + 14000)[tail],)
    return "onepastmaximum", state, steps, ticks, answer


def _ladder(ticks):
    state = (0,) * 16
    step = tuple(tuple(int(j == i or j + 1 == i) for j in range(16)) + (int(i == 0),)
                 for i in range(16))
    answer = tuple(comb(ticks, k) for k in range(1, 17))
    return "ladder", state, (step,), ticks, answer


def _depots(ticks):
    stock = tuple(311 * i - 900 for i in range(8))
    balances = tuple(73 - 51 * i for i in range(8))
    changes = tuple((1 if i % 2 == 0 else -1) * (1_000_000 - 13 * i) for i in range(8))
    rates = tuple(90_000 - 31 * i for i in range(8))
    fees = tuple(7 * i - 19 for i in range(8))

    def phase(k):
        depot, charge = divmod(k, 2)
        if not charge:
            return tuple(_copy(j, changes[depot] if j == depot else 0) for j in range(16))
        row = tuple(rates[depot] if j == depot else int(j == depot + 8)
                    for j in range(16)) + (fees[depot],)
        return tuple(row if j == depot + 8 else _copy(j) for j in range(16))

    steps = tuple(phase(k) for k in range(16))
    events = tuple((ticks + 15 - k) // 16 for k in range(16))
    final = tuple(stock[i] + changes[i] * events[2 * i] for i in range(8))

    def billed(i):
        count = events[2 * i + 1]
        units = count * stock[i] + changes[i] * count * (count + 1) // 2
        return balances[i] + rates[i] * units + fees[i] * count

    answer = final + tuple(billed(i) for i in range(8))
    return "depotcharges", stock + balances, steps, ticks, answer


def _redistribution(ticks):
    state = tuple(v for i in range(8) for v in (13 + 2 * i, -14 - 2 * i))
    factors = tuple(v for k in range(1, 9) for v in (k, -k))
    offsets = tuple(2 * i - 13 for i in range(16))
    step = tuple(tuple(int(i == j) + 100_000 * factors[i] for j in range(16))
                 + (offsets[i],) for i in range(16))
    # Opposite adjustments cancel in the total, leaving a rise of 32 per tick.
    cumulative = -8 * ticks + 16 * ticks * (ticks - 1)
    answer = tuple(state[i] + ticks * offsets[i] + 100_000 * factors[i] * cumulative
                   for i in range(16))
    return "redistribution", state, (step,), ticks, answer


def cases():
    edge = 922_337_203_685_477
    return (_pipeline(3), _reflection(2), _ring(edge), _lower(edge), _past(edge),
            _ladder(10**15), _depots(10**15 - 1), _redistribution(10**15 - 37))
