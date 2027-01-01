"""Whole buses for separate groups visiting successive hill stops."""


def cases():
    def fare(p):
        total = 0
        group = p["hikers"]
        for km in range(1, p["n"] + 1):
            # Each bus takes a group starting at one of these passenger indices.
            buses = len(range(0, group, p["seats"]))
            price = p["dispatch"] + km * p.get("perkm", 0)
            price += km * km * p.get("climb", 0)
            price += km * buses * p.get("coord", 0)
            total += buses * price
            group += p["extra"]
        return total

    hill = dict(n=5, hikers=31, extra=1, seats=16, dispatch=4000, climb=7)
    fleet = dict(n=11, hikers=35, extra=5, seats=20, dispatch=4600, coord=40)
    returntrip = dict(n=17, hikers=49, extra=-3, seats=16, dispatch=3500, perkm=150)

    return (
        ("Just below and above two full buses",
         "sum(((hikers + extra*x + seats - 1)//seats) * "
         "(dispatch + climb*(x + 1)**2) for x in range(n))",
         hill, fare(hill)),
        ("Regrouped bus count for convoy charges",
         "sum(dispatch*((hikers + extra*x + seats - 1)//seats) + "
         "coord*(x + 1)*((seats - 1 + (x + 1)*extra + hikers - extra)//seats)**2 "
         "for x in range(n))",
         fleet, fare(fleet)),
        ("Shrinking groups priced by negative floor",
         "sum(-((-hikers - extra*x)//seats) * "
         "(dispatch + perkm*(x + 1)) for x in range(n))",
         returntrip, fare(returntrip)),
        ("Quadratic passenger growth inside the floor",
         "sum(((hikers + extra*x*x + seats - 1)//seats) * "
         "(dispatch + climb*(x + 1)**2) for x in range(n))",
         hill.copy(), None),
        ("Convoy and dispatch use different growth rates",
         "sum(dispatch*((hikers + extra*x + seats - 1)//seats) + "
         "coord*(x + 1)*((seats - 1 + x*(extra + 1) + hikers)//seats)**2 "
         "for x in range(n))",
         fleet.copy(), None),
        ("Cubic mileage times bus count exceeds degree three",
         "sum(-((-hikers - extra*x)//seats) * "
         "(dispatch + perkm*(x + 1)**3) for x in range(n))",
         returntrip.copy(), None),
    )
