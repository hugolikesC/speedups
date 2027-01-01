"""Total shipment capacity across stages of a cargo game.

Each stage starts with empty depots. One crate fits in each cell of a
square depot. A new depot opens after each stage, and the player earns
a fixed token reward. Each time the token balance reaches the upgrade
price, the game spends that amount to add one row and one column to
every depot, including future ones. Spare tokens carry forward.

At the start of stage x, exactly x rewards have arrived. To count
upgrades, add these rewards to the starting tokens, divide by the price
and round down. Multiply the upgraded square area by the open depot
count, then sum over the stages to get the maximum crates shipped.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    price = rng.randint(12, 35)
    params = dict(n=n, depots=rng.randint(1, 4), side=rng.randint(2, 6),
                  tokens=rng.randrange(price), reward=rng.randint(3, 10),
                  price=price)
    source = ("sum((depots + x) * (side + ((tokens + reward * x) // price))**2 "
              "for x in range(n))")
    return source, params


def direct(params):
    n = params["n"]
    depots = params["depots"]
    side = params["side"]
    tokens = params["tokens"]
    reward = params["reward"]
    price = params["price"]
    total = 0
    for x in range(n):
        size = side + (tokens + reward * x) // price
        total += (depots + x) * size * size
    return total
