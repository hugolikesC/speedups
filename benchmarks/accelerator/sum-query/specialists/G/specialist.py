"""Exact sum for the unfiltered trip, bike, rack and van comprehension."""


def solve(data):
    trips = data["trips"]
    bikes = data["bikes"]
    racks = data["racks"]
    vans = data["vans"]
    if not trips or not bikes or not racks or not vans:
        return 0

    riders = rider_days = fitted = rack_days = distance = 0
    for people, days, attachments, km in trips:
        riders += people
        rider_days += people * days
        fitted += attachments
        rack_days += attachments * days
        distance += km

    first = later = booking = 0
    for _, start, extra, fee in bikes:
        first += start
        later += extra
        booking += fee
    bike_cost = booking * len(trips) + first * riders + later * (rider_days - riders)

    rack_cost = 0
    if fitted or rack_days:
        fitting = daily = removal = 0
        for _, install, hire, remove in racks:
            fitting += install
            daily += hire
            removal += remove
        rack_cost = (fitting + removal) * fitted + daily * rack_days

    callout = mileage = loading = 0
    for _, base, per_km, per_bike in vans:
        callout += base
        mileage += per_km
        loading += per_bike
    van_cost = callout * len(trips) + mileage * distance + loading * riders

    # Each two-table sum recurs once per choice from the other catalogs.
    b, r, v = len(bikes), len(racks), len(vans)
    return bike_cost * r * v + rack_cost * b * v + van_cost * b * r
