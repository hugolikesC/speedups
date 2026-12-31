"""Sum budget margins for the unfiltered camping query."""


def _column_totals(rows):
    first = second = third = fourth = 0
    for a, b, c, d in rows:
        first += a
        second += b
        third += c
        fourth += d
    return first, second, third, fourth


def solve(data):
    trips = data["itineraries"]
    pitches = data["campsites"]
    tents = data["rentals"]
    kits = data["packages"]
    if not trips or not pitches or not tents or not kits:
        return 0

    nights = campers = camper_nights = car_nights = budgets = 0
    for duration, people, cars, budget in trips:
        nights += duration
        campers += people
        camper_nights += duration * people
        car_nights += duration * cars
        budgets += budget

    tent_rates = tent_fees = 0
    for nightly, minutes, wage, cleaning in tents:
        tent_rates += nightly
        tent_fees += minutes * wage + cleaning

    site, admission, parking, booking = _column_totals(pitches)
    bedding, laundry, stove, delivery = _column_totals(kits)
    trip_count = len(trips)
    pitch_count = len(pitches)
    tent_count = len(tents)
    kit_count = len(kits)

    # Each subtotal covers every trip paired with one category of option.
    pitch_cost = (nights * site + camper_nights * admission
                  + car_nights * parking + trip_count * booking)
    tent_cost = nights * tent_rates + trip_count * tent_fees
    kit_cost = (camper_nights * bedding + campers * laundry
                + nights * stove + trip_count * delivery)

    # Replicate each subtotal over the two remaining categories.
    return ((budgets * pitch_count - pitch_cost) * tent_count * kit_count
            - tent_cost * pitch_count * kit_count
            - kit_cost * pitch_count * tent_count)
