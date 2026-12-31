"""Table reader cases with a clean full table and four defective endings."""


def cases():
    empty = b'{"red":[],"blue":[]}'
    spaced = (b' \t{\r\n "bl\\u0075e"\t: [ [ -0, -0,\n-0 , -0 ],'
              b' [-1000000,1000000,-42,7] ],\r"\\u0072ed" : [ [5,-3,0,-8] ] }\n')
    decoded = {"blue": [[0, 0, 0, 0], [-1000000, 1000000, -42, 7]],
               "red": [[5, -3, 0, -8]]}

    # Place the final sign at the end of a 4096-byte input block.
    head = b'{"red":[[1,2,3,4]],"blue":[' + b'[0,0,0,0],' * 400 + b'[5,6,7,'
    split = head.ljust(4095) + b'-1000000]]}\r\n'
    across = {"red": [[1, 2, 3, 4]],
              "blue": [[0, 0, 0, 0] for _ in range(400)] + [[5, 6, 7, -1000000]]}

    # Each prefix row has a distinct index so truncation or reordering shows.
    prefix = (b'{"blue":[[-7,5,4,-0]],"red":['
              + b''.join(b'[%d,-%d,-0,1],' % (i, i) for i in range(16383))
              + b'[17,-19,1000000,')
    rows = [[i, -i, 0, 1] for i in range(16383)]
    rows.append([17, -19, 1000000, -1000000])
    full = prefix + b'-1000000]]}'

    return (
        ("empty", empty, {"red": [], "blue": []}),
        ("spaced", spaced, decoded),
        ("split", split, across),
        ("full", full, {"blue": [[-7, 5, 4, 0]], "red": rows}),
        ("digits", prefix + b'-1' + b'0' * 256 + b']]}', None),
        ("extra", prefix + b'-1000000],[0,0,0,0]]}', None),
        ("leading", prefix + b'-01000000]]}', None),
        ("bracket", prefix + b'-1000000]}', None),
    )
