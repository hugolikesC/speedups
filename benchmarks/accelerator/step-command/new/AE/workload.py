"""Departmental email backlogs, dispatch counts and message-minutes."""


def _batch(department, orders, shipping, returns):
    a, b, c = (int(department == i) for i in range(3))
    return (
        (1 - a, 0, 0, 0, 0, 0, 0, orders),
        (0, 1 - b, 0, 0, 0, 0, 0, shipping),
        (0, 0, 1 - c, 0, 0, 0, 0, returns),
        (a, 0, 0, 1, 0, 0, 0, 0),
        (0, b, 0, 0, 1, 0, 0, 0),
        (0, 0, c, 0, 0, 1, 0, 0),
        (1, 1, 1, 0, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    # Decode an integer profile in fixed radices so the same shop receives
    # identical figures independently of the interpreter's random library.
    profile = (2 * abs(seed) + int(seed < 0) + 1) * 7365928149032674519836571

    def choose(count):
        nonlocal profile
        profile, value = divmod(profile, count)
        return value

    queues = (5 + choose(21), 4 + choose(31), 2 + choose(9))
    sent = (200 + choose(1800), 100 + choose(800), 30 + choose(230))
    waiting = sent[0] + 2 * sent[1] + 3 * sent[2] + choose(500)
    state = queues + sent + (waiting,)
    schedule = tuple(_batch(team, 8 + choose(13), 3 + choose(10), 1 + choose(4))
                     for team in (0, 1, 0, 2))
    return state, schedule, ticks


def direct(state, schedule, ticks):
    orders, shipping, returns, sent_orders, sent_shipping, sent_returns, waiting = state
    phase = 0
    for _ in range(ticks):
        step = schedule[phase]
        waiting += orders + shipping + returns
        if step[3][0]:
            sent_orders += orders
            orders = 0
        elif step[4][1]:
            sent_shipping += shipping
            shipping = 0
        else:
            sent_returns += returns
            returns = 0
        orders += step[0][-1]
        shipping += step[1][-1]
        returns += step[2][-1]
        phase += 1
        if phase == 4:
            phase = 0
    return orders, shipping, returns, sent_orders, sent_shipping, sent_returns, waiting
