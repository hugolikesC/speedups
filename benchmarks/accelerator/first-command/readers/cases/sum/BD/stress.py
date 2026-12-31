"""Byte-level fixtures for a two-table integer reader."""


def cases():
    bounds = (
        b'{"blue":[[-0,-0,-0,-0],[1000000,-1000000,1,-1]],'
        b'"red":[[-999999,999999,-10,0]]}'
    )
    spaced = (
        b' \t\r\n{ "\\u0072e\\u0064"\t: [\n  [ 42, -0,\t-7, 1000000 ] ,\r\n'
        b' [ -1000000, 0, 2, 5 ] ] , "b\\u006cue" \r: [\t] }\r\n'
    )
    # A 128 by 128 coordinate grid fills the table exactly.
    grid = [[x, y, 0, -1000000] for x in range(128) for y in range(128)]
    packed = b",".join(b"[%d,%d,-0,-1000000]" % divmod(i, 128) for i in range(16384))
    full = b'{"red":[],"blue":[' + packed + b']}'

    # Leave the table structure intact while changing a single numeric field.
    overflow = b'{"red":[[1' + b'0' * 65536 + b'42,1,2,3]],"blue":[]}'
    padded = b'{"blue":[],"red":[[1,-' + b'0' * 8193 + b',2,3]]}'
    decimal = b'{"red":[],"blue":[[-3,0,17.' + b'0' * 32768 + b',8]]}'
    # Drop just the outer array closer after the final complete row.
    truncated = full[:-2] + b'}'

    return (
        ("empty", b'{"red":[],"blue":[]}', {"red": [], "blue": []}),
        ("bounds", bounds, {
            "blue": [[0, 0, 0, 0], [1000000, -1000000, 1, -1]],
            "red": [[-999999, 999999, -10, 0]],
        }),
        ("spaced", spaced, {"red": [[42, 0, -7, 1000000], [-1000000, 0, 2, 5]], "blue": []}),
        ("full", full, {"red": [], "blue": grid}),
        ("overflow", overflow, None),
        ("padded", padded, None),
        ("decimal", decimal, None),
        ("truncated", truncated, None),
    )
