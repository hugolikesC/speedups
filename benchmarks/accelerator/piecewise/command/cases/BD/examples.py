"""Dispatch queues and the choice of a calibration start time."""


def cases():
    # Parcel-seconds in storage. Arrivals surge from second 20000 through
    # 180000. Intake pauses strictly between 69950 and the first departure.
    surge = ("if", ">=", -1, 200000, -20000 * 180000, 8, 2)
    arrivals = ("if", ">", -1, 139950, -69950 * 70000, 0, surge)
    # A parcel arriving at a departure must wait for the next truck.
    later = ("if", "<", 0, 1, -145000, 145000, 200000)
    truck = ("if", "<", 0, 1, -70000, 70000, later)
    queue = ("*", arrivals, ("-", truck, "x"))

    # Sum squared timing errors across eligible calibration starts in ns.
    # The preferred instant lies in a maintenance gap with half-tick edges.
    horizon = 10**15
    centre = horizon // 2
    offset = ("-", "x", ("*", 500, ("*", 1000000, 1000000)))
    penalty = ("*", offset, offset)
    radius_twice = 2 * 30000000000 + 1
    gap = ("if", ">", -4, 8 * centre, radius_twice**2 - 4 * centre**2, 0, penalty)
    # The booking includes both endpoints at one tenth and nine tenths.
    edge = horizon // 10
    booking = ("if", ">=", -1, horizon, -edge * (horizon - edge), gap, 0)

    return (("dispatch", 200000, queue), ("calibration", horizon, booking))
