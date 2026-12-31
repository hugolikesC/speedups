"""Eight synthetic checks for signed totals in a billing ledger."""


def cases():
    m = 1000000
    fill = (7, m, m, m)
    undo = (7, -m, m, m)
    tariff_sum = "sum(post[1] * post[2] * post[3] * tariff[1] * tariff[2] * tariff[3] for post in postings for tariff in tariffs if tariff[0] == post[0])"

    # Identical multisets in the two books give a zero sum on key 4.
    # Swapping the entries preserves the weight and negates the difference.
    common = ((4, m, m, m), (4, m, m, m), (4, -m, m, m), (4, 17, 3, 5))
    return (
        ("missing-tariffs", tariff_sum,
         {"postings": (fill,), "tariffs": ()}, 0),

        # Before the first reversal the prefix total is 512 * m**6.
        ("delayed-reversals", tariff_sum,
         {"postings": (fill,) * 128 + (undo,) * 128,
          "tariffs": (fill,) * 4}, 0),

        # Key 8 contributes 2**(15+16+16+16), key 9 subtracts one.
        ("last-positive-cent",
         "sum(move[1] * move[2] * move[3] * unit[1] for move in moves for unit in units if move[0] == unit[0])",
         {"moves": (fill, fill, (8, 32768, 65536, 65536), undo, undo, (9, -1, 1, 1)),
          "units": ((7, m, 0, 0), (8, 65536, 0, 0), (9, 1, 0, 0))},
         2**63 - 1),

        # Only the asymmetric pair on key 5 survives.
        ("negative-endpoint",
         "sum((sale[1] - refund[1]) * sale[2] * refund[2] * sale[3] * refund[3] for sale in sales for refund in refunds if refund[0] == sale[0])",
         {"sales": common + ((5, 0, 32768, 65536),),
          "refunds": common[::-1] + ((5, 1, 65536, 65536),)},
         -(2**63)),

        # The positive adjustment at 10 reaches only tier 11. Its
        # reversal at 11 reaches neither tier. Earlier rows cancel.
        ("strict-cutoff",
         "sum(job[1] * job[2] * job[3] * tier[1] * tier[2] * tier[3] for job in jobs for tier in tiers if job[0] < tier[0])",
         {"jobs": (fill, (10, 32768, 65536, 65536), undo, (11, -32768, 65536, 65536)),
          "tiers": ((10, m, m, m), (11, 65536, 1, 1))},
         2**63),

        # The signed quantities wash out. Each of four entries still
        # pays a fixed handling fee of three on two copies.
        ("retained-fees",
         "sum((entry[1] * price[1] * price[2] * price[3] + entry[2]) * entry[3] for entry in entries for price in prices if price[0] == entry[0])",
         {"entries": ((7, m, 3, 2), (7, -m, 3, 2)) * 2,
          "prices": (fill,)}, 24),

        # One net dispatch follows two identical kit lines. The other
        # route has a price but no dispatches.
        ("duplicate-components",
         "sum(batch[1] * batch[2] * batch[3] * part[2] * part[3] * rate[1] * rate[2] * rate[3] for batch in batches for part in parts if part[0] == batch[0] for rate in rates if rate[0] == part[1])",
         {"batches": (fill, undo, fill),
          "parts": ((7, 2, m, m), (3, 8, m, m), (7, 2, m, m)),
          "rates": ((2, m, m, m), (8, -m, m, m))},
         2 * m**8),

        # Six sums expand to 64 products. Each of the two plans sees
        # a single net negative unit and five remaining factors of 2*m.
        ("combined-volumes",
         "sum((plan[0] + plan[1]) * (plan[2] + plan[3]) * (cost[0] + cost[1]) * (cost[2] + cost[3]) * (volume[0] + volume[1]) * (volume[2] + volume[3]) for plan in plans for cost in costs for volume in volumes)",
         {"plans": ((m, m, m, m),) * 2, "costs": ((m, m, m, m),),
          "volumes": ((m, m, m, m), (-m, -m, m, m), (0, -1, m, m))},
         -2 * (2 * m)**5),
    )
