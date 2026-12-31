"""Synthetic billing totals with selective joins and large signed products."""


def cases():
    million = 1000000
    boundary = 1 << 63
    shipment_cost = (
        "sum(shipment[1] * shipment[2] * tariff[1] * tariff[2] - tariff[3] "
        "for shipment in shipments for tariff in tariffs if shipment[0] < tariff[0])"
    )

    # The exceptional shipment is just below the sole higher threshold.
    # All duplicate rows on either side give equality or a reversed order.
    border = (million, million, million, 0)
    lower = (million - 1, million, million, 1)
    threshold = (million, million, million, 1)
    freight = {
        "shipments": (border,) * 127 + (lower,) + (border,) * 128,
        "tariffs": (lower,) * 255 + (threshold,),
    }

    # Three factors of 2^16 and one factor of 2^15 give a positive charge
    # of 2^63 before it is subtracted from a zero balance.
    readings = {
        "samples": ((-million, million, million, million),) * 7
                   + ((1 - million, 65536, 65536, 65536),),
        "credits": ((1 - million, 5, million, 0), (-million, 0, 32768, 0),
                    (1 - million, 9, million, 0)),
    }

    # The two widths sum to 65536. Deducting one unit gives the largest
    # signed 64-bit answer even though the gross area charge is larger.
    cutting = {
        "rolls": ((-1, million, million, million), (0, 32768, 32768, 65536),
                  (17, 8, 9, 11)),
        "tiles": ((1, million, million, 7), (0, 65536, 32768, 1),
                  (1, million, million, 7)),
    }

    # One adjustment is outside the excluded class. Its signed rate
    # produces -2^63 before the last additional unit is charged.
    adjustments = {
        "debits": ((8, 65536, 65536, 65536), (7, million, million, million),
                   (7, million, million, million)),
        "exclusions": ((7, -32768, 1, 0),),
    }

    # The difference of the two price factors is exactly one since
    # (m-1)^2 - (m-2)m = 1. The common quantity supplies the result.
    repricing = {
        "invoices": ((42, million, 999983, 999998), (43, 9, 12, 25),
                     (44, 1000, 2, 65)),
        "quotes": ((41, 9, 12, 25), (42, 999999, 999999, million),
                   (45, 1000, 2, 65)),
    }

    # One reversal of 100 lots cancels 100 separate unit postings.
    # An unrelated seven-unit posting remains. Code 9 has no rate.
    ledger = {
        "postings": ((3, 1, million, million),) * 100
                    + ((9, million, million, million), (3, -100, million, million),
                       (4, 7, 1, 1)),
        "scales": ((4, 1, 0, 0), (3, million, 0, 0)),
    }

    # Only job 30, pack type 501 and price level 3 meet every condition.
    # Seven independent factors of a million give 10^42.
    factory = {
        "jobs": ((31, million, million, 4), (32, million, million, 1),
                 (30, million, million, 2), (33, million, million, 2)),
        "packs": ((30, million, million, 503), (31, million, million, 501),
                  (32, million, million, 504), (34, million, million, 501),
                  (30, million, million, 501)),
        "parts": ((502, million, million, 1), (501, million, million, 0),
                  (502, million, million, 0)),
        "prices": ((2, million, 0, 0), (3, million, 0, 0), (1, million, 0, 0)),
    }

    return (
        ("One higher freight tariff", shipment_cost, freight, 10**24 - 1),
        ("Minimum remaining credit",
         "sum(credit[1] - sample[1] * sample[2] * sample[3] * credit[2] "
         "for sample in samples for credit in credits if sample[0] > credit[0])",
         readings, -boundary),
        ("Maximum cutting charge",
         "sum((roll[1] + roll[2]) * roll[3] * tile[1] * tile[2] - tile[3] "
         "for roll in rolls for tile in tiles if tile[0] == roll[0])",
         cutting, boundary - 1),
        ("Debit below signed minimum",
         "sum(debit[1] * debit[2] * debit[3] * exclusion[1] - exclusion[2] "
         "for debit in debits for exclusion in exclusions if debit[0] != exclusion[0])",
         adjustments, -boundary - 1),
        ("Nearly equal invoice prices",
         "sum(invoice[1] * invoice[2] * quote[1] * quote[2] "
         "- invoice[1] * invoice[2] * invoice[3] * quote[3] "
         "for invoice in invoices for quote in quotes if invoice[0] == quote[0])",
         repricing, 999983000000),
        ("One bulk reversal",
         "sum(posting[1] * posting[2] * posting[3] * scale[1] "
         "for posting in postings for scale in scales if scale[0] == posting[0])",
         ledger, 7),
        ("One eligible factory order",
         "sum(job[1] * job[2] * pack[1] * pack[2] * part[1] * part[2] * price[1] "
         "for job in jobs for pack in packs if job[0] == pack[0] "
         "for part in parts if part[0] == pack[3] "
         "for price in prices if price[0] > job[3])",
         factory, 10**42),
        ("Empty tariff list", shipment_cost, {"shipments": (lower,), "tariffs": ()}, 0),
    )
