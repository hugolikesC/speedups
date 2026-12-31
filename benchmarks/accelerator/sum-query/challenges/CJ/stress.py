"""Shared equality and range keys in exact integer sums."""


def cases():
    Orders = ((2, 8, 3, 1), (0, -3, 1, 4), (2, 8, 3, 1), (-1, 5, 0, 9))
    Fees = ((2, 0, 3, 0), (2, 1, -2, 0), (0, 3, 1, 1), (1, 0, 9, 0))
    Tiers = ((0, 3, 0, 1), (2, -1, 0, 0), (2, -1, 0, 0), (3, 7, 2, 0))
    source = "sum((order[1] - fee[2]) * tier[1] for order in Orders for fee in Fees if fee[0] == order[0] for tier in Tiers if order[0] >= tier[0])"
    expected = sum((order[1] - fee[2]) * tier[1]
                   for order in Orders for fee in Fees if fee[0] == order[0]
                   for tier in Tiers if order[0] >= tier[0])
    yield "inclusive", source, {"Orders": Orders, "Fees": Fees, "Tiers": Tiers}, expected

    Asks = ((0, 0, 4, 0), (0, 2, -1, 1), (0, 2, -1, 1))
    Lots = ((3, 0, 0, -1), (5, 0, 0, 0), (-4, 0, 0, 2), (7, 0, 0, 1))
    Rebates = ((0, -2, -1, 0), (1, 3, 0, 1), (0, 2, 2, 0), (0, 1, 0, 2))
    source = "sum((ask[2] + lot[0]) * rebate[1] for ask in Asks for lot in Lots if lot[3] < ask[1] for rebate in Rebates if lot[3] == rebate[2])"
    expected = sum((ask[2] + lot[0]) * rebate[1]
                   for ask in Asks for lot in Lots if lot[3] < ask[1]
                   for rebate in Rebates if lot[3] == rebate[2])
    yield "strict", source, {"Asks": Asks, "Lots": Lots, "Rebates": Rebates}, expected

    Batches = ((0, 2, 4, 1), (0, -1, 2, 2), (3, 4, 0, 3))
    Marks = ((0, 1, 0, 0), (0, 1, 0, 0), (1, 2, 2, 0), (0, 3, 1, 0))
    Lows = ((1, 0, 3, 0), (2, 0, 5, 1), (0, 0, -1, 0))
    Highs = ((1, 1, 7, 2), (2, 0, 1, 0), (3, 0, 4, 0))
    source = "sum(batch[1] * (high[2] - low[2]) for batch in Batches for mark in Marks if batch[3] == mark[1] for low in Lows if low[0] <= mark[1] for high in Highs if batch[3] < high[0])"
    expected = sum(batch[1] * (high[2] - low[2])
                   for batch in Batches for mark in Marks if batch[3] == mark[1]
                   for low in Lows if low[0] <= mark[1]
                   for high in Highs if batch[3] < high[0])
    yield "bracket", source, {"Batches": Batches, "Marks": Marks,
                              "Lows": Lows, "Highs": Highs}, expected

    Sales = ((2, 1, -1, 0), (2, 1, -1, 0), (0, 3, 0, 1))
    Rates = ((-1, 1, 0, 4), (-1, 1, 0, -4), (0, 1, 0, 0))
    Taxes = ((0, -1, 2, 1), (0, 0, 5, 1), (1, 1, -3, 2))
    Units = ((0, 0, 2, 1), (0, 1, -1, 0))
    source = "sum((rate[3] * rate[3] - tax[2]) * unit[2] for sale in Sales for rate in Rates if sale[2] == rate[0] for tax in Taxes if tax[1] != sale[2] for unit in Units if unit[1] > rate[0])"
    expected = sum((rate[3] * rate[3] - tax[2]) * unit[2]
                   for sale in Sales for rate in Rates if sale[2] == rate[0]
                   for tax in Taxes if tax[1] != sale[2]
                   for unit in Units if unit[1] > rate[0])
    yield "squares", source, {"Sales": Sales, "Rates": Rates,
                              "Taxes": Taxes, "Units": Units}, expected

    m = 1_000_000
    Bids = ((1, 2, 3, -m), (1, 2, 3, m), (1, 2, 3, m))
    Limits = ((2, 0, -m, 0), (3, 0, 0, 0), (3, 0, m, 1))
    Lefts = ((-m, 0, 0, 0), (-m, 0, 0, 0), (m, 1, 2, 3))
    Rights = ((0, -m, 0, 0), (1, m, 0, 1), (2, m, 2, 0))
    source = "sum(-7 for bid in Bids for bound in Limits if bound[2] >= bid[3] for leftrow in Lefts if leftrow[0] == bid[3] for rightrow in Rights if bound[2] == rightrow[1])"
    expected = sum(-7 for bid in Bids for bound in Limits if bound[2] >= bid[3]
                   for leftrow in Lefts if leftrow[0] == bid[3]
                   for rightrow in Rights if bound[2] == rightrow[1])
    yield "extremes", source, {"Bids": Bids, "Limits": Limits,
                               "Lefts": Lefts, "Rights": Rights}, expected

    Rows = ((1, 0, 2, 5), (2, 0, 1, -3), (1, 0, 1, 2))
    Coefs = ((0, 2, 1, 0), (0, -1, 2, 0))
    Starts = ((1, 2, 0, 0), (2, -1, 0, 0))
    Stops = ((1, -3, 0, 0), (2, 4, 0, 0))
    Tags = ((0, 0, 0, 1), (0, 0, 0, 2), (0, 0, 0, 2))
    source = "sum((row[3] - coef[1]) * (stop[1] + start[1]) for row in Rows for coef in Coefs if row[0] == coef[2] for start in Starts if start[0] <= coef[2] for stop in Stops if stop[0] <= row[2] for tag in Tags if tag[3] == row[2])"
    expected = sum((row[3] - coef[1]) * (stop[1] + start[1])
                   for row in Rows for coef in Coefs if row[0] == coef[2]
                   for start in Starts if start[0] <= coef[2]
                   for stop in Stops if stop[0] <= row[2]
                   for tag in Tags if tag[3] == row[2])
    yield "twokeys", source, {"Rows": Rows, "Coefs": Coefs, "Starts": Starts,
                              "Stops": Stops, "Tags": Tags}, expected

    Nodes = ((0, 1, 8, 0), (0, 3, 5, 1))
    Links = ((0, 2, 3, 0), (1, 3, 1, 1), (2, 2, 2, 2), (3, 0, 2, 4))
    Badges = ((0, 1, 2, 1), (2, 0, 4, 2), (1, 1, 1, 3))
    Caps = ((2, 1, 1, 3), (0, 0, 0, 0))
    source = "sum((node[2] - edge[2]) * (badge[2] + 1) for node in Nodes for edge in Links if node[1] > edge[0] for badge in Badges if badge[3] == edge[0] for cap in Caps if cap[2] == node[1])"
    expected = sum((node[2] - edge[2]) * (badge[2] + 1)
                   for node in Nodes for edge in Links if node[1] > edge[0]
                   for badge in Badges if badge[3] == edge[0]
                   for cap in Caps if cap[2] == node[1])
    yield "hollow", source, {"Nodes": Nodes, "Links": Links,
                             "Badges": Badges, "Caps": Caps}, expected

    P = ((0, 2, 0, 1), (1, -1, 0, 1))
    Q = ((0, 1, 0, 2), (0, 1, 0, 2))
    R = ((-1, 3, 0, 1), (0, 4, 0, 2), (1, 1, 0, 3))
    S = ((0, -2, 0, 0), (1, 2, 1, 1))
    T = ((-1, 4, 1, 0), (0, 8, 0, 0))
    U = ((0, 2, 1, 3), (1, -1, 0, 1))
    V = ((-1, 6, 1, 1), (0, 7, 2, 2))
    W = ((0, 1, 1, 1), (0, -2, 2, 2))
    source = "sum((p[1] + q[1]) * (r[1] - p[1]) * (s[1] + q[1]) * (t[1] - r[1]) * (u[1] + p[1]) * (v[1] - w[1]) for p in P for q in Q if p[0] == q[0] for r in R if r[0] <= q[0] for s in S if p[0] <= s[0] for t in T if r[0] == t[0] for u in U if s[0] == u[0] for v in V if q[0] > v[0] for w in W if p[0] == w[0])"
    expected = sum((p[1] + q[1]) * (r[1] - p[1]) * (s[1] + q[1])
                   * (t[1] - r[1]) * (u[1] + p[1]) * (v[1] - w[1])
                   for p in P for q in Q if p[0] == q[0]
                   for r in R if r[0] <= q[0] for s in S if p[0] <= s[0]
                   for t in T if r[0] == t[0] for u in U if s[0] == u[0]
                   for v in V if q[0] > v[0] for w in W if p[0] == w[0])
    yield "fanout", source, {"P": P, "Q": Q, "R": R, "S": S,
                             "T": T, "U": U, "V": V, "W": W}, expected
