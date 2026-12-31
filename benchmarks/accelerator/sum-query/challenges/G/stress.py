"""Comparison direction and inclusion of tied values in sum comprehensions."""


def cases():
    trays = ((4, 2, 0, 7), (0, 3, 0, 0), (4, -1, 0, 9))
    lots = ((9, 0, 4, 5), (2, 1, 4, 5), (3, 1, 1, -2), (0, 2, 0, 3), (0, 3, 6, 7))

    source = "sum(lot[3] * tray[1] for tray in trays for lot in lots if lot[2] <= tray[0])"
    expected = sum(lot[3] * tray[1] for tray in trays for lot in lots if lot[2] <= tray[0])
    yield "within", source, {"trays": trays, "lots": lots}, expected

    source = "sum(lot[3] * tray[1] for tray in trays for lot in lots if lot[2] > tray[0])"
    expected = sum(lot[3] * tray[1] for tray in trays for lot in lots if lot[2] > tray[0])
    yield "above", source, {"trays": trays, "lots": lots}, expected

    source = "sum(lot[3] * tray[1] for tray in trays for lot in lots if tray[0] <= lot[2])"
    expected = sum(lot[3] * tray[1] for tray in trays for lot in lots if tray[0] <= lot[2])
    yield "atleast", source, {"trays": trays, "lots": lots}, expected

    source = "sum(lot[3] * tray[1] for tray in trays for lot in lots if tray[0] > lot[2])"
    expected = sum(lot[3] * tray[1] for tray in trays for lot in lots if tray[0] > lot[2])
    yield "below", source, {"trays": trays, "lots": lots}, expected

    marks = ((1, -2, 0, 0), (2, -1, 0, 0), (3, 0, 0, 0), (4, 1, 0, 0))
    starts = ((0, 0, 0, -2), (0, 0, 0, -2), (0, 0, 0, 0))
    stops = ((0, 0, -1, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 1, 0))
    source = ("sum(1 for mark in marks for start in starts if start[3] <= mark[1] "
              "for stop in stops if stop[2] > mark[1])")
    expected = sum(1 for mark in marks for start in starts if start[3] <= mark[1]
                   for stop in stops if stop[2] > mark[1])
    yield "windows", source, {"marks": marks, "starts": starts, "stops": stops}, expected

    jobs = ((2, 0, 0, 10), (4, 0, 0, 20), (5, 0, 0, -3))
    crews = ((0, 2, 3, 1), (0, 4, 4, 2), (0, 4, 4, 2), (0, 6, 10, 0))
    fees = ((0, 5, 0, 0), (0, -2, 1, 0), (0, 6, 2, 0))
    source = ("sum((job[3] - crew[2]) * fee[1] for job in jobs "
              "for crew in crews if job[0] <= crew[1] for fee in fees if crew[3] > fee[2])")
    expected = sum((job[3] - crew[2]) * fee[1] for job in jobs
                   for crew in crews if job[0] <= crew[1] for fee in fees if crew[3] > fee[2])
    yield "chain", source, {"jobs": jobs, "crews": crews, "fees": fees}, expected

    edges = ((0, 0, 0, -1000000), (0, 0, 0, 1000000))
    factors = ((-1, 2, 0, 0), (0, -2, 0, 0), (4, 7, 0, 0))
    samples = ((0, 0, -1000000, 0), (0, 0, 0, 0), (0, 0, 1000000, 0), (0, 0, 1000000, 0))
    caps = ((0, -1, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))
    source = ("sum((sample[2] - edge[3] + 1) * (sample[2] - edge[3] + 1) "
              "* (sample[2] - edge[3] + 1) * factor[1] for edge in edges for factor in factors "
              "for sample in samples if sample[2] > edge[3] for cap in caps if factor[0] <= cap[1])")
    expected = sum((sample[2] - edge[3] + 1) * (sample[2] - edge[3] + 1)
                   * (sample[2] - edge[3] + 1) * factor[1] for edge in edges for factor in factors
                   for sample in samples if sample[2] > edge[3] for cap in caps if factor[0] <= cap[1])
    data = {"edges": edges, "factors": factors, "samples": samples, "caps": caps}
    yield "interleaved", source, data, expected

    credits = ((0, 2, -1, 0), (0, 2, -1, 0))
    charges = ((4, -1, 0, 0), (7, -1, 0, 0))
    source = "sum(-7 for credit in credits for charge in charges if credit[2] > charge[1])"
    expected = sum(-7 for credit in credits for charge in charges if credit[2] > charge[1])
    yield "ties", source, {"credits": credits, "charges": charges}, expected
