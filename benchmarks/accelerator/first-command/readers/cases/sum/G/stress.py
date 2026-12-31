"""Signed zero and decimal boundaries in two synthetic counter tables."""


def cases():
    empty = b'{"red":[],"blue":[]}'
    paired = b'{"blue":[[-0,0,-0,0],[0,-0,0,-0]],"red":[[-0,-0,-0,-0]]}'
    spaced = (
        b' \r\n{\t"r\\u0065d" : [ [ -1000000,\t-0 , 1, 1000000 ] ],\n'
        b' "bl\\u0075e"\r:\t[ [0, -1, -0\r\n, 0] ] }\t\n'
    )

    # Keep the sign of a zero in the input even though both signs have
    # the same integer value in the expected rows.
    indices = range(16384)
    red = b",".join(b"[-0,%d,%d,1000000]" % (i, -i) for i in indices)
    blue = b",".join(b"[-1000000,%d,%d,-0]" % (-i, i) for i in indices)
    full = b'{"red":[' + red + b'],"blue":[' + blue + b']}'
    tables = {
        "red": [[0, i, -i, 1000000] for i in indices],
        "blue": [[-1000000, -i, i, 0] for i in indices],
    }

    # Append one digit to the final negative zero before the closing brackets.
    late = full[:-3] + b"0" + full[-3:]
    huge = b'{"red":[[0,-0,-1' + b"0" * 512 + b',0]],"blue":[]}'
    return (
        ("empty", empty, {"red": [], "blue": []}),
        ("paired", paired, {"blue": [[0] * 4, [0] * 4], "red": [[0] * 4]}),
        ("spaced", spaced, {"red": [[-1000000, 0, 1, 1000000]], "blue": [[0, -1, 0, 0]]}),
        ("full", full, tables),
        ("doubled", b'{"blue":[[00,-0,0,0]],"red":[]}', None),
        ("padded", b'{"red":[[0,0,-01,0]],"blue":[]}', None),
        ("late", late, None),
        ("huge", huge, None),
    )
