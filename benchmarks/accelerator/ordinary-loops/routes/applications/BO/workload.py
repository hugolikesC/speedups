"""How many millilitres of rinse water does a parts finishing line use in n seconds?

The controller runs a series of one-minute conditioning passes on new brushes,
then repeats a spray, drain and part exchange cycle. Spray draws from the tank.
Filtered water returned during drainage counts as a credit. Recipes vary the
number of passes, pump rates, cycle lengths and controller state numbers.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    rate = rng.randint(40, 110)
    program = []
    for step in range(rng.randint(12, 27)):
        # Increase spray flow as the brushes run in.
        flow = rate + step
        spray = rng.randint(32, 48)
        program.extend([flow] * spray)
        program.extend([-(3 * flow // 4)] * (60 - spray))

    production = len(program)
    spray = rng.randint(45, 120)
    drain = rng.randint(10, spray - 1)
    exchange = rng.randint(4, 16)
    program.extend([rate] * spray)
    program.extend([-rng.randint(rate // 2, rate)] * drain)
    program.extend([0] * exchange)

    states = list(range(len(program)))
    rng.shuffle(states)
    links = [0] * len(states)
    costs = [0] * len(states)
    for state, following, volume in zip(states, states[1:] + [states[production]], program):
        links[state] = following
        costs[state] = volume
    return n, states[0], links, costs


def total(n, initial, links, costs):
    result = 0
    state = initial
    for i in range(n):
        result += costs[state]
        state = links[state]
    return result


def check(n, initial, links, costs):
    """Compose blocks of 1, 2, 4, ... seconds and apply the selected blocks."""
    amount = 0
    state = initial
    while n:
        if n & 1:
            amount += costs[state]
            state = links[state]
        n >>= 1
        if n:
            costs = [a + costs[b] for a, b in zip(costs, links)]
            links = [links[b] for b in links]
    return amount
