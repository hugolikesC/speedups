"""Paired table documents at the signed field limits."""


def _table(rows):
    fields = (b"[%d,%d,%d,%d]" % tuple(row) for row in rows)
    return b"[" + b",".join(fields) + b"]"


def cases():
    limits = b'{"blue":[[-1000000,1000000,-0,0]],"red":[[999999,-999999,1000000,-1000000]]}'
    spaced = (
        b'\r\n{\t"\\u0072e\\u0064" : [ \n'
        b' [ -0, \t-999999,\r1000000 , -1000000 ] ,'
        b' [ 999999,-1,0,\t1] ],\r\n'
        b' "b\\u006cue"\t: [ [ -1000000 , 0, -0, 1000000 ] ]\n}\t'
    )
    red = []
    for i in range(16384):
        value = 1000000 - i
        row = [1000000, -1000000, value, -value]
        offset = i % 4
        red.append(row[offset:] + row[:offset])
    blue = [row[::-1] for row in reversed(red)]
    blue_rows = _table(blue)
    packed = b'{"red":' + _table(red) + b',"blue":' + blue_rows + b"}"
    above = b'{"red":[],"blue":' + blue_rows.removesuffix(b"1000000]]") + b"1000001]]}"
    below = limits.replace(b"-1000000", b"-1000001", 1)
    padded = b'{"red":[[0,-' + b"0" * 256 + b'1000000,1,2]],"blue":[]}'
    cutoff = b'{"red":[],"blue":[[-1000000,1000000,-0,999999]}'
    return (
        ("empty", b'{"red":[],"blue":[]}', {"red": [], "blue": []}),
        ("limits", limits, {"blue": [[-1000000, 1000000, 0, 0]],
                            "red": [[999999, -999999, 1000000, -1000000]]}),
        ("spaced", spaced, {"red": [[0, -999999, 1000000, -1000000], [999999, -1, 0, 1]],
                            "blue": [[-1000000, 0, 0, 1000000]]}),
        ("packed", packed, {"red": red, "blue": blue}),
        ("above", above, None),
        ("below", below, None),
        ("padded", padded, None),
        ("cutoff", cutoff, None),
    )
