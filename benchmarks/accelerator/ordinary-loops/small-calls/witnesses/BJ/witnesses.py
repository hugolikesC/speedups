"""Processing charges for fixed recording jobs on a 10 kHz sensor logger.

Each channel supplies one reading per tick. The only argument is the charge
in credits per reading, so even a price of one can cover billions of cells.
"""


def two_minute_test(price):
    return sum(price for tick in range(1_200_000) for channel in range(2))


def hourly_run(price):
    return sum(price for tick in range(36_000_000) for channel in range(1, 9))


def daily_run(price):
    return sum(price for tick in range(864_000_000) for channel in range(128))


def witnesses():
    # Derive counts from recording durations and installed channels.
    # The hourly job numbers channels from 1 through 8 inclusive.
    readings_per_minute = 60 * 10_000
    test = readings_per_minute * 2 * 2
    hour = readings_per_minute * 60 * 8
    day = readings_per_minute * 60 * 24 * 128
    return [
        (two_minute_test, (3,), {}, 3 * test),
        (two_minute_test, (), {"price": 0}, 0),
        (hourly_run, (1,), {}, hour),
        (hourly_run, (), {"price": 17}, 17 * hour),
        (daily_run, (1,), {}, day),
        (daily_run, (), {"price": 29}, 29 * day),
    ]
