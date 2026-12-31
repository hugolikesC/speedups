"""Documents for a reader accepting two tables of four integer columns."""


def _table(rows):
    return b"[" + b",".join(b"[%d,%d,%d,%d]" % tuple(row) for row in rows) + b"]"


def cases():
    red = [[i, -i, 1000000 - i, i - 1000000] for i in range(16384)]
    blue = [[-i, i, i - 1000000, 1000000 - i] for i in range(16383, -1, -1)]
    full = b'{"red":' + _table(red) + b',"blue":' + _table(blue) + b"}"
    extra = full[:-2] + b",[0,0,0,0]]}"
    large = str(-(2**256 + 1)).encode("ascii")
    return (
        ("empty", b'{"red":[],"blue":[]}', {"red": [], "blue": []}),
        (
            "limits",
            b'{"blue":[[-1000000,1000000,-0,0]],"red":[[7,-9,0,-0]]}',
            {"blue": [[-1000000, 1000000, 0, 0]], "red": [[7, -9, 0, 0]]},
        ),
        (
            "escaped",
            b' \r\n{\t"\\u0072e\\u0064" : [ [ -0,\t-0, 4,-7 ],\r\n'
            b'[1, 2, 3, 4] ] , "\\u0062l\\u0075e"\n:\t[ ] }\r\n',
            {"red": [[0, 0, 4, -7], [1, 2, 3, 4]], "blue": []},
        ),
        ("capacity", full, {"red": red, "blue": blue}),
        ("excess", extra, None),
        ("wide", b'{"red":[],"blue":[[4,-3,2,' + large + b"]]}", None),
        ("leading", b'{"red":[[0,-00,2,3]],"blue":[]}', None),
        ("unfinished", b'{"blue":[],"red":[[1,2,3,4]}', None),
    )
