"""Morning planning calls to a municipal park furniture workshop.

Each approved park plan has six estimates in order of parts, inspection
time, slat stock, van route, bench wages and table deliveries. A revision
gets a separate plan number. Crews working from the same revision can
ask for identical estimates during the same dispatch meeting.

Three priority sites open the meeting with different work orders. Stores
then checks the bench crew's parts list again before issuing materials.
Later calls mix full work orders with requests for individual figures.
The number of active plans and attention to priority sites vary by day.
This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    """Return the first count estimates in arrival order within one meeting."""
    if not 1 <= count <= 128:
        raise ValueError("expected 1 to 128 requests")
    rng = Random(seed)
    plans = rng.sample(range(21), rng.randint(10, 21))
    priority = plans[:3]
    attention = rng.randint(10, 70)
    bench = (0, 2, 4)
    inspection = (1, 3)
    picnic = (0, 5, 3)
    orders = (bench, inspection, picnic)

    opening = list(zip(priority, orders))
    rng.shuffle(opening)
    calls = [6 * plan + op for plan, order in opening for op in order]
    calls.append(6 * priority[0])  # Stores confirms the original parts quote.

    while len(calls) < count:
        pool = priority if rng.randrange(100) < attention else plans
        plan = rng.choice(pool)
        order = rng.choice(orders)
        if rng.randrange(3) == 0:
            order = (rng.choice(order),)
        calls.extend(6 * plan + op for op in order)
    return tuple(calls[:count])
