"""Signed adjustments for two synthetic stock ledgers."""


def _rows(values, separator=b","):
    body = separator.join(b"[%d,%d,%d,%d]" % tuple(row) for row in values)
    return b"[" + body + b"]"


def cases():
    compact = b'{"red":[[-1,1,-0,0]],"blue":[]}'
    spaced = (b' \r{\n "bl\\u0075e" : [ [ -0, -1, 1, -0 ],\r\n'
              b'\t[ 2, -0, -0, -2 ] ], "r\\u0065d" : '
              b'[[ -1000000, 1000000, -9, 9 ]] }\t')

    powers = [10**i for i in range(7)]
    red = [[v - 1, -v, v, 1 - v] for v in powers]
    blue = [row[::-1] for row in reversed(red)]
    digits = (b'{"blue":' + _rows(blue, b",\n ") +
              b',\n "red":' + _rows(red, b",\t") + b"}")

    credits = [[i, -i, i - 1_000_000, 1_000_000 - i] for i in range(16_384)]
    debits = [[b, a, d, c] for a, b, c, d in credits]
    opening = b'{"red":' + _rows(credits) + b',"blue":'
    capacity = opening + _rows(debits) + b"}"

    return (
        ("compact", compact, {"red": [[-1, 1, 0, 0]], "blue": []}),
        ("spaced", spaced, {"blue": [[0, -1, 1, 0], [2, 0, 0, -2]],
                            "red": [[-1_000_000, 1_000_000, -9, 9]]}),
        ("digits", digits, {"blue": blue, "red": red}),
        ("capacity", capacity, {"red": credits, "blue": debits}),
        ("below", b'{"blue":[[-1000001,1000000,-1,1]],"red":[]}', None),
        ("above", opening + b'[[-1000000,2,-2,1000001]]}', None),
        ("padded", b'{"red":[[5,-' + b"0" * 8192 + b'7,9,-8]],"blue":[]}', None),
        ("unclosed", b'{"red":[[8,-2,3,-4]],"blue":[[4,-1,2,-9]}', None),
    )
