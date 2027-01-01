"""Arrival order of requests during a town bus dispatch handover.

Each service plan has six fixed reports covering duty costs, journey times,
bus rotation, route deviations, diversion delays and fleet recovery, in order.
A desk requests one or two reports at a time. Two desks can independently
ask about the same plan, and a controller may confirm a recent figure.
A different plan gets its own six identifiers even for the same report types.

This is a synthetic traffic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    plans = rng.sample(range(21), rng.randint(6, 21))
    trunk, feeder = plans[:2]
    dispatch = (3, 2)
    passenger_info = (1, 4)
    depot = (2, 5)
    connections = (3, 1)
    relief = (5, 0)

    # At handover, dispatch and depot both check the trunk rotation.
    # Five desks cover nine distinct reports in ten arrivals.
    opening = [(trunk, dispatch), (trunk, passenger_info), (trunk, depot),
               (feeder, connections), (feeder, relief)]
    rng.shuffle(opening)
    requests = [6 * plan + report for plan, panel in opening for report in panel]

    # On disrupted shifts more enquiries concern the same two lines.
    focus = rng.randint(1, 6)
    panels = (dispatch, passenger_info, depot, connections, relief, (2,), (3,), (4,))
    while len(requests) < count:
        if rng.randrange(6) == 0:
            requests.append(rng.choice(requests[-8:]))
            continue
        if rng.randrange(8) < focus:
            plan = rng.choice((trunk, trunk, feeder))
        else:
            plan = rng.choice(plans)
        for report in rng.choice(panels):
            requests.append(6 * plan + report)
    return tuple(requests[:count])
