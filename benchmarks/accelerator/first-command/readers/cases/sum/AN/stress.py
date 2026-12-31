"""Two required tables of signed adjustments for a synthetic inventory import."""


def cases():
    empty = b'{"red":[],"blue":[]}'
    spaced = (
        b'\r\n{\t"\\u0062lue" : [  ],\n "r\\u0065d"\r:'
        b' [ [ -0,\t0, 1000000, -1000000 ] ] }\t'
    )
    mixed = b'{"red":[[0,-1,2,-3],[4,5,-6,7]],"blue":[[-8,9,-10,11]]}'

    rows = b",".join(
        b"[%d,-%d,%d,%d]" % (i, i, i - 1000000, 1000000 - i)
        for i in range(16384)
    )
    blue = [[i, -i, i - 1000000, 1000000 - i] for i in range(16384)]
    start, end = b'{"blue":[', b'],"red":[]}'
    overflow = rows.rsplit(b",", 1)[0] + b",1" + b"0" * 128 + b"]"

    return (
        ("empty", empty, {"red": [], "blue": []}),
        ("spaced", spaced, {"red": [[0, 0, 1000000, -1000000]], "blue": []}),
        ("mixed", mixed, {"red": [[0, -1, 2, -3], [4, 5, -6, 7]], "blue": [[-8, 9, -10, 11]]}),
        ("capacity", start + rows + end, {"red": [], "blue": blue}),
        ("missing", b'{"red":[]}', None),
        ("unfinished", b'{"red":[],"blue":[}', None),
        ("padded", spaced.replace(b"-0,", b"-00,"), None),
        ("overflow", start + overflow + end, None),
    )
