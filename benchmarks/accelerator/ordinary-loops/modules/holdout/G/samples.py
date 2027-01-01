"""Find packing calculations after commented imports and small rate tables."""


def cases():
    setup = (
        b"# import cartons\n"
        b"# from orders import parcel_count\n"
        b"# from labels import parcel_total\n"
        b"# import dispatch\n"
        b"PACK_SIZE = 6\n\n"
    )
    parcels = (
        b"def parcel_total(n):\n"
        b"    count = 0\n"
        b"    for row in range(n):\n"
        b"        count += row + 1\n"
        b"    return count\n"
    )
    short = setup + parcels

    old_lines = b"".join(
        b"# from packing_line_%03d import parcel_total, label_count\n" % i
        for i in range(96)
    )
    note = b"# Local replacement for the old def parcel_total(n)\n"
    prefix = old_lines + setup + note
    large = prefix + parcels + b"\nBOX_LIMIT = 48\n"
    parcel_line = prefix.count(b"\n") + 1

    tables = b"".join(
        b"# from zone_%02d import (\n#     rate, surcharge,\n# )\nRATE_%02d = %d\n\n"
        % (zone, zone, 5 + zone % 7)
        for zone in range(80)
    )
    helper = b"def postage_total_net(n):\n    return n * 3\n\n"
    postage = (
        b"def postage_total(\n"
        b"    n, rate,\n"
        b"):\n"
        b"    cost = 0\n"
        b"    for box in range(n):\n"
        b"        cost += rate * (box + 1)\n"
        b"    return cost\n"
    )
    rates = (tables + helper + postage).replace(b"\n", b"\r\n")
    helper_line = tables.count(b"\n") + 1
    postage_line = helper_line + helper.count(b"\n")

    return (
        (short, setup.count(b"\n") + 1, "parcel_total"),
        (short, 3, "parcel_total"),
        (large, parcel_line, "parcel_total"),
        (large, parcel_line - 1, "parcel_total"),
        (large, parcel_line, "parcel_count"),
        (rates, helper_line, "postage_total_net"),
        (rates, helper_line, "postage_total"),
        (rates, postage_line, "postage_total"),
        (rates, postage_line + 1, "postage_total"),
    )
