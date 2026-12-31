"""Count ordered pairs of links meeting at a direct directory."""

SOURCE = "sum(arrival[3] * departure[2] for arrival in traffic for departure in traffic2 if arrival[0] == departure[0])"


def direct(data):
    traffic = data["traffic"]
    traffic2 = data["traffic2"]
    return sum(
        arrival[3] * departure[2]
        for arrival in traffic
        for departure in traffic2 if arrival[0] == departure[0]
    )


def specialist(data):
    arrivals = data["traffic"]
    departures = data["traffic2"]
    if not arrivals or not departures:
        return 0

    folders = {}
    lookup = folders.get
    if arrivals is departures:
        # Both independent choices use the same rows. Gather both totals
        # together and retain the combinations of a row with itself.
        for directory, _, outgoing, incoming in arrivals:
            totals = lookup(directory)
            if totals is None:
                folders[directory] = [incoming, outgoing]
            else:
                totals[0] += incoming
                totals[1] += outgoing
        return sum(a * b for a, b in folders.values())

    # Different bindings can have unrelated rows and different lengths.
    total = 0
    if len(arrivals) <= len(departures):
        for directory, _, _, incoming in arrivals:
            if incoming:
                folders[directory] = lookup(directory, 0) + incoming
        for directory, _, outgoing, _ in departures:
            if outgoing:
                total += lookup(directory, 0) * outgoing
    else:
        for directory, _, outgoing, _ in departures:
            if outgoing:
                folders[directory] = lookup(directory, 0) + outgoing
        for directory, _, _, incoming in arrivals:
            if incoming:
                total += lookup(directory, 0) * incoming
    return total
