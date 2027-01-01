"""Sum the shuttle bill in cents using the powers of the day index.

The fleet's combined rate grows linearly. One-way kilometres per vehicle
grow quadratically because both trip count and distance increase. Their
product is cubic. Sum the four terms once, then include the return legs.
"""


def total(
    n, coaches, vans, trips, leg_km, coach_rate, van_rate,
    extra_coaches, extra_vans, extra_trips, extension_km,
):
    if n == 0:
        return 0
    rate = coaches * coach_rate + vans * van_rate
    distance = trips * leg_km
    if n == 1:
        return 2 * rate * distance

    increase = extra_coaches * coach_rate + extra_vans * van_rate
    linear = trips * extension_km + extra_trips * leg_km
    quadratic = extra_trips * extension_km

    # Multiply the distance polynomial by rate + increase * day.
    a = distance * rate
    b = linear * rate + distance * increase
    c = quadratic * rate + linear * increase
    d = quadratic * increase

    # For days 0 through n - 1 the sum of cubes is the squared sum of days.
    days = n * (n - 1) // 2
    squares = days * (2 * n - 1) // 3
    return 2 * (n * a + days * (b + days * d) + squares * c)
