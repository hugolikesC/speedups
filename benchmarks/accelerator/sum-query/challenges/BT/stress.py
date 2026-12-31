"""Small integer sums with several exclusions in the same query."""


def cases():
    # A hub can source each part from any other hub.
    Hubs = ((1, 2, 0, 0), (2, -1, 0, 0), (3, 1, 0, 0))
    Pumps = ((1, 1, 0, 0), (2, 11, 0, 0), (2, 11, 0, 0))
    Belts = ((1, 2, 0, 0), (2, 12, 0, 0))
    Hoses = ((1, 3, 0, 0), (2, 13, 0, 0))
    Valves = ((1, 4, 0, 0), (2, 14, 0, 0))
    Motors = ((1, 5, 0, 0), (2, 15, 0, 0))
    Gauges = ((1, 6, 0, 0), (2, 16, 0, 0))
    Seals = ((1, 7, 0, 0), (2, 17, 0, 0))
    yield (
        "spares",
        "sum(hub[1] * (pump[1] + belt[1] + hose[1] + valve[1] + motor[1] + gauge[1] + seal[1]) for hub in Hubs for pump in Pumps if pump[0] != hub[0] for belt in Belts if hub[0] != belt[0] for hose in Hoses if hose[0] != hub[0] for valve in Valves if hub[0] != valve[0] for motor in Motors if motor[0] != hub[0] for gauge in Gauges if hub[0] != gauge[0] for seal in Seals if seal[0] != hub[0])",
        dict(Hubs=Hubs, Pumps=Pumps, Belts=Belts, Hoses=Hoses, Valves=Valves,
             Motors=Motors, Gauges=Gauges, Seals=Seals),
        sum(
            hub[1] * (pump[1] + belt[1] + hose[1] + valve[1] + motor[1] + gauge[1] + seal[1])
            for hub in Hubs
            for pump in Pumps if pump[0] != hub[0]
            for belt in Belts if hub[0] != belt[0]
            for hose in Hoses if hose[0] != hub[0]
            for valve in Valves if hub[0] != valve[0]
            for motor in Motors if motor[0] != hub[0]
            for gauge in Gauges if hub[0] != gauge[0]
            for seal in Seals if seal[0] != hub[0]
        ),
    )

    # Adjacent stages must choose different channels.
    A = ((0, 10000, 1, 0), (1, -20000, 1, 0))
    B = ((0, 10000, 2, 0), (1, -20000, 2, 0))
    C = ((0, 10000, 3, 0), (1, -20000, 3, 0))
    D = ((0, 10000, 4, 0), (1, -20000, 4, 0))
    E = ((0, 10000, 5, 0), (1, -20000, 5, 0))
    F = ((0, 10000, 6, 0), (1, -20000, 6, 0))
    G = ((0, 10000, 7, 0), (1, -20000, 7, 0))
    H = ((0, 10000, 8, 0), (1, -20000, 8, 0))
    yield (
        "stages",
        "sum(a[1] * b[1] * c[1] * d[1] * e[1] * f[1] * g[1] * h[1] for a in A for b in B if a[0] != b[0] for c in C if c[0] != b[0] for d in D if c[0] != d[0] for e in E if e[0] != d[0] for f in F if e[0] != f[0] for g in G if g[0] != f[0] for h in H if g[0] != h[0])",
        dict(A=A, B=B, C=C, D=D, E=E, F=F, G=G, H=H),
        sum(
            a[1] * b[1] * c[1] * d[1] * e[1] * f[1] * g[1] * h[1]
            for a in A
            for b in B if a[0] != b[0]
            for c in C if c[0] != b[0]
            for d in D if c[0] != d[0]
            for e in E if e[0] != d[0]
            for f in F if e[0] != f[0]
            for g in G if g[0] != f[0]
            for h in H if g[0] != h[0]
        ),
    )

    # Token amounts cancel globally. Two identical zones count separately.
    Buyers = ((1, 5, 0, 0), (2, 4, 0, 0), (3, 6, 0, 0))
    Offers = ((10, 1, 3, 0), (20, 2, 4, 0), (30, 1, 7, 0))
    Tokens = ((0, 0, 10, 2), (0, 0, 10, 3), (0, 0, 20, -5))
    Zones = ((0, 1, 0, 0), (0, 1, 0, 0), (0, 2, 0, 0))
    yield (
        "rebates",
        "sum((buyer[1] - 2) * offer[2] * token[3] for buyer in Buyers for offer in Offers if buyer[0] != offer[1] for token in Tokens if token[2] != offer[0] for zone in Zones if zone[1] != buyer[0])",
        dict(Buyers=Buyers, Offers=Offers, Tokens=Tokens, Zones=Zones),
        sum(
            (buyer[1] - 2) * offer[2] * token[3]
            for buyer in Buyers
            for offer in Offers if buyer[0] != offer[1]
            for token in Tokens if token[2] != offer[0]
            for zone in Zones if zone[1] != buyer[0]
        ),
    )

    # Bays match stops by location. Slots exclude a specific bay.
    Legs = ((1, 2, 6, 0), (2, 1, 3, 0))
    Vans = ((1, 4, 0, 8), (2, 5, 0, 7))
    Stops = ((1, 8, 4, 0), (2, 9, 1, 0), (3, 7, 3, 0))
    Bays = ((1, 8, 0, 3), (2, 9, 0, 6))
    Fees = ((0, 4, 1, 0), (0, 5, -2, 0))
    Slots = ((1, 0, 0, 0), (2, 0, 0, 0), (2, 0, 0, 0))
    yield (
        "routes",
        "sum((leg[2] - stop[2]) * (van[3] - bay[3]) - fee[2] for leg in Legs for van in Vans if van[0] != leg[0] for stop in Stops if leg[1] != stop[0] for bay in Bays if bay[1] == stop[1] for fee in Fees if fee[1] != van[1] for slot in Slots if slot[0] != bay[0])",
        dict(Legs=Legs, Vans=Vans, Stops=Stops, Bays=Bays, Fees=Fees, Slots=Slots),
        sum(
            (leg[2] - stop[2]) * (van[3] - bay[3]) - fee[2]
            for leg in Legs
            for van in Vans if van[0] != leg[0]
            for stop in Stops if leg[1] != stop[0]
            for bay in Bays if bay[1] == stop[1]
            for fee in Fees if fee[1] != van[1]
            for slot in Slots if slot[0] != bay[0]
        ),
    )

    # Independent printing and packaging choices interact in the last factor.
    Papers = ((1, 1, 0, 0), (2, 2, 0, 0))
    Inks = ((1, 0, 3, 0), (2, 0, 4, 0))
    Rolls = ((1, 0, 0, 6), (2, 0, 0, 7))
    Boxes = ((1, 1, 0, 0), (2, 2, 0, 0))
    Labels = ((1, 0, 1, 0), (2, 0, 3, 0))
    Wraps = ((1, 0, 0, 3), (2, 0, 0, 4))
    yield (
        "bundles",
        "sum((paper[1] + 2) * (ink[2] - 1) * (roll[3] + 1) * (box[1] + 3) * (label[2] - 2) * (wrap[3] + paper[1]) for paper in Papers for ink in Inks if paper[0] != ink[0] for roll in Rolls if roll[0] != ink[0] for box in Boxes for label in Labels if box[0] != label[0] for wrap in Wraps if wrap[0] != box[0])",
        dict(Papers=Papers, Inks=Inks, Rolls=Rolls, Boxes=Boxes, Labels=Labels, Wraps=Wraps),
        sum(
            (paper[1] + 2) * (ink[2] - 1) * (roll[3] + 1)
            * (box[1] + 3) * (label[2] - 2) * (wrap[3] + paper[1])
            for paper in Papers
            for ink in Inks if paper[0] != ink[0]
            for roll in Rolls if roll[0] != ink[0]
            for box in Boxes
            for label in Labels if box[0] != label[0]
            for wrap in Wraps if wrap[0] != box[0]
        ),
    )

    # Every feasible tool rules out both rooms.
    Tasks = ((1, 0, 0, 0), (2, 0, 0, 0))
    Workers = ((1, 1, 0, 0), (2, 1, 0, 0))
    Windows = ((1, 1, 0, 0), (2, 2, 0, 0))
    Tools = ((1, 0, 0, 0), (2, 0, 0, 0))
    Rooms = ((1, 0, 0, 0), (1, 0, 0, 0))
    yield (
        "blackout",
        "sum(-2 * (4 - 7) for task in Tasks for worker in Workers if task[0] != worker[0] for window in Windows if window[1] != worker[1] for tool in Tools if tool[0] != window[0] for room in Rooms if room[0] != tool[0])",
        dict(Tasks=Tasks, Workers=Workers, Windows=Windows, Tools=Tools, Rooms=Rooms),
        sum(
            -2 * (4 - 7)
            for task in Tasks
            for worker in Workers if task[0] != worker[0]
            for window in Windows if window[1] != worker[1]
            for tool in Tools if tool[0] != window[0]
            for room in Rooms if room[0] != tool[0]
        ),
    )

    Teams = ((1, 3, 0, 0), (2, 7, 0, 0))
    Judges = ((2, 4, 0, 0), (1, 3, 0, 0))
    Coaches = ()
    Scores = ((1, 1, 0, 0), (2, 5, 0, 0))
    Panels = ((2, 0, 0, 0), (1, 0, 0, 0))
    yield (
        "vacant",
        "sum((team[1] + judge[1]) * score[1] - team[1] * team[1] for team in Teams for judge in Judges if judge[0] != team[0] for coach in Coaches if coach[0] != judge[0] for score in Scores if score[0] != coach[0] for panel in Panels if panel[0] != team[0])",
        dict(Teams=Teams, Judges=Judges, Coaches=Coaches, Scores=Scores, Panels=Panels),
        sum(
            (team[1] + judge[1]) * score[1] - team[1] * team[1]
            for team in Teams
            for judge in Judges if judge[0] != team[0]
            for coach in Coaches if coach[0] != judge[0]
            for score in Scores if score[0] != coach[0]
            for panel in Panels if panel[0] != team[0]
        ),
    )

    # Four different exclusion keys per lot, then an inclusive rule on tax.
    Lots = ((1, 2, -1000000, 1000000), (2, 1, 1000000, -999999))
    Bids = ((1, 5, 0, 0), (2, 8, 0, 0))
    Asks = ((1, 3, 0, 0), (2, 6, 0, 0))
    Tags = ((0, -1000000, 7, 0), (0, 1000000, -3, 0))
    Taxes = ((-999999, 2, 1, 0), (1000000, 1, -2, 0))
    Rules = ((0, 1, 0, 0), (0, 2, 0, 0))
    yield (
        "ledger",
        "sum((lot[2] * lot[2] - lot[3] * lot[3]) * (bid[1] - ask[1]) + tag[2] - tax[2] for lot in Lots for bid in Bids if bid[0] != lot[0] for ask in Asks if lot[1] != ask[0] for tag in Tags if tag[1] != lot[2] for tax in Taxes if lot[3] != tax[0] for rule in Rules if rule[1] <= tax[1])",
        dict(Lots=Lots, Bids=Bids, Asks=Asks, Tags=Tags, Taxes=Taxes, Rules=Rules),
        sum(
            (lot[2] * lot[2] - lot[3] * lot[3]) * (bid[1] - ask[1]) + tag[2] - tax[2]
            for lot in Lots
            for bid in Bids if bid[0] != lot[0]
            for ask in Asks if lot[1] != ask[0]
            for tag in Tags if tag[1] != lot[2]
            for tax in Taxes if lot[3] != tax[0]
            for rule in Rules if rule[1] <= tax[1]
        ),
    )
