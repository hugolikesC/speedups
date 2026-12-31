"""Four table documents and four variants with late errors."""


def cases():
    empty = b'{"red":[],"blue":[]}'
    spaced = (b' \t{\r\n  "bl\\u0075e" : [ [ -0, 0, -0, 0 ] ],\n'
              b'  "\\u0072ed"\t: [ [ 7,\r 7,\t 7, -0\t] ]\r\n}\n')
    spaced_values = {"blue": [[0, 0, 0, 0]], "red": [[7, 7, 7, 0]]}

    # Each ten-row block changes only the last digit of the last field.
    block = b"".join(b"[-876543,876543,1000000,-99999%d]," % i for i in range(10))
    bands = (b'{"red":[[5,5,5,5]],"blue":[' + block * 100
             + b'[-876543,876543,1000000,-1000000]]}')
    rows = [[-876543, 876543, 1000000, -999990 - i % 10] for i in range(1000)]
    rows.append([-876543, 876543, 1000000, -1000000])

    # The first table already has a row when the second hits its own limit.
    group = b"[0,1,0,0],[0,1,0,-0],[0,1,0,1],[0,1,0,-1]"
    full = b'{"blue":[[0,1,0,0]],"red":[' + b",".join([group] * 4096) + b"]}"
    values = [[0, 1, 0, z] for _ in range(4096) for z in (0, 0, 1, -1)]
    return (
        ("empty", empty, {"red": [], "blue": []}),
        ("spaced", spaced, spaced_values),
        ("bands", bands, {"red": [[5, 5, 5, 5]], "blue": rows}),
        ("full", full, {"blue": [[0, 1, 0, 0]], "red": values}),
        ("truncated", empty[:-1], None),
        ("padded", spaced.replace(b"-0\t", b"-00\t"), None),
        ("outside", bands[:-4] + b"1]]}", None),
        ("excess", full[:-2] + b",[0,1,0,0]]}", None),
    )
