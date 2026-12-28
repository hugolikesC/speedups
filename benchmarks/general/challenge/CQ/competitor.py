"""Fixed-width record conversions using parallel lanes of a Python integer."""


def _triples(pages, luma):
    answers = []
    previous = None
    size = -1
    for page in pages:
        if page != previous:
            if len(page) != size:
                size = len(page)
                unit = int.from_bytes(b"\x01\0\0" * (size // 3), "little")
                field = unit * 255
                bias = unit << (7 if luma else 9)
            x = int.from_bytes(page, "little")
            a = x & field
            b = (x >> 8) & field
            c = (x >> 16) & field
            if luma:
                value = a * 77 + b * 150 + c * 29 + bias
                result = value.to_bytes(size, "little")[1::3]
            else:
                # A 512 bias keeps subtraction in-lane. Bit 9 means c >= a+b.
                value = bias + c - a - b
                keep = ((value >> 9) & unit) * 255
                result = (value & keep).to_bytes(size, "little")[::3]
            previous = page
        answers.append(result)
    return tuple(answers)


def _departures(pages):
    # Only values 0 through 59 are used. bytes.translate needs 256 entries.
    tens = (b"000000000011111111112222222222333333333344444444445555555555"
            + b"\0" * 196)
    ones = b"0123456789" * 25 + b"012345"
    answers = []
    previous = None
    size = -1
    for page in pages:
        if page != previous:
            if len(page) != size:
                size = len(page)
                count = size // 2
                unit = int.from_bytes(b"\x01\0" * count, "little")
                low7, low5, bias = unit * 127, unit * 31, unit * 7
            x = int.from_bytes(page, "little")
            # For m in [0,1439], (17*m + floor(m/16) + 7) >> 10 == m//60.
            hour = ((17 * x + ((x >> 4) & low7) + bias) >> 10) & low5
            # Each little-endian pair now holds minute, hour.
            pairs = (x + hour * (256 - 60)).to_bytes(size, "little")
            hi = pairs.translate(tens)
            lo = pairs.translate(ones)
            row = bytearray(b"00:00" * count)
            row[0::5] = hi[1::2]
            row[1::5] = lo[1::2]
            row[3::5] = hi[::2]
            row[4::5] = lo[::2]
            result = bytes(row)
            previous = page
        answers.append(result)
    return tuple(answers)


def competitor(payload):
    """Return a full immutable result for every valid input page in order."""
    kind, pages = payload
    if kind == "time":
        return _departures(pages)
    if kind == "rgb" or kind == "stock":
        return _triples(pages, kind == "rgb")
    raise ValueError("unknown operation")
