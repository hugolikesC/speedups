"""Weighing two colours of recycled granules for a panel production line."""


def _cycle(light_bulk, dark_bulk, light_trim, dark_trim, finish, preload, ratio):
    # Columns are light, dark, mixer, receiver, bagged, balance, wait, offset.
    clear = (0, 0, 0, 0, 0, 0, 0, 0)
    mix = (0, 0, 1, 0, 0, 0, 0, 0)
    receive = (0, 0, 0, 1, 0, 0, 0, 0)
    bag = (0, 0, 0, 0, 1, 0, 0, 0)
    balance = (0, 0, 0, 0, 0, 1, 0, 0)
    wait = (1, 1, 0, 0, 0, 0, 1, 0)

    bulk = (
        (1, 0, 0, 0, 0, 0, 0, light_bulk),
        (0, 1, 0, 0, 0, 0, 0, dark_bulk),
        mix, receive, bag, balance, wait,
    )
    trim_and_drain = (
        (1, 0, 0, 0, 0, 0, 0, light_trim),
        (0, 1, 0, 0, 0, 0, 0, dark_trim),
        clear,
        (0, 0, 1, 1, 0, 0, 0, 0),
        bag, balance, wait,
    )
    transfer_light = (
        clear,
        (0, 1, 0, 0, 0, 0, 0, finish),
        (1, 0, 1, 0, 0, 0, 0, 0),
        clear,
        (0, 0, 0, 1, 1, 0, 0, 0),
        balance, wait,
    )
    transfer_dark = (
        (1, 0, 0, 0, 0, 0, 0, preload),
        clear,
        (0, 1, 1, 0, 0, 0, 0, 0),
        receive, bag,
        (0, ratio, -1, 0, 0, 1, 0, 0),
        wait,
    )
    return bulk, trim_and_drain, transfer_light, transfer_dark


def generate(seed, ticks):
    """Set the feed sizes and carry-in stock independently of the horizon."""
    from random import Random

    draw = Random(seed).getrandbits
    ratio = 4 + draw(2)
    dark_target = 900 + 10 * draw(6)
    preload = 50 + draw(5)
    light_trim = 125 + draw(6)
    dark_trim = 40 + draw(5)
    finish = 5 + draw(3)
    light_bulk = ratio * dark_target - preload - light_trim + draw(4) - 7
    dark_bulk = dark_target - dark_trim - finish
    schedule = _cycle(light_bulk, dark_bulk, light_trim, dark_trim, finish, preload, ratio)
    state = (
        preload + draw(5), draw(4), (ratio + 1) * dark_target + draw(6) - 32,
        draw(8), 0, 0, 0,
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Replay each actual transfer with all counters held in local variables."""
    light, dark, mixer, receiver, bagged, balance, wait = state
    bulk, trim, first, second = schedule
    light_bulk, dark_bulk = bulk[0][-1], bulk[1][-1]
    light_trim, dark_trim = trim[0][-1], trim[1][-1]
    finish, preload, ratio = first[1][-1], second[0][-1], second[5][1]

    cycles, tail = divmod(ticks, 4)
    for _ in range(cycles):
        wait += light + dark
        light += light_bulk
        dark += dark_bulk

        wait += light + dark
        light += light_trim
        dark += dark_trim
        receiver, mixer = receiver + mixer, 0

        wait += light + dark
        mixer, light = mixer + light, 0
        dark += finish
        bagged, receiver = bagged + receiver, 0

        wait += light + dark
        balance += ratio * dark - mixer
        mixer, dark = mixer + dark, 0
        light += preload

    if tail:
        wait += light + dark
        light += light_bulk
        dark += dark_bulk
    if tail >= 2:
        wait += light + dark
        light += light_trim
        dark += dark_trim
        receiver, mixer = receiver + mixer, 0
    if tail == 3:
        wait += light + dark
        mixer, light = mixer + light, 0
        dark += finish
        bagged, receiver = bagged + receiver, 0
    return light, dark, mixer, receiver, bagged, balance, wait
