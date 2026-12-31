"""Four-column counters from two low-activity production lines."""


def cases():
    blank = b"[0,0,0,0]"
    limits = (
        b' \r\n{\t"r\\u0065d" : [ [-0,-1000000, 0,1000000],\r[0,\t0,-0,1] ],'
        b'\n "bl\\u0075e" : [ [ 0 , -0 , 0 , -0 ] ] }\t\r\n'
    )

    # A correction closes each red batch. A new count opens each blue batch.
    red = (blank + b",") * 255 + b"[0,0,-1,0]"
    blue = b"[0,1,0,0]" + (b"," + blank) * 127
    pulses = (
        b'{"red":[' + b",".join([red] * 64)
        + b'],"blue":[' + b",".join([blue] * 128) + b"]}"
    )
    shift = (
        b'{"blue": [\n' + b'\t[ 0, -0, 0, 0 ],\r\n' * 4095
        + b'\t[-1, 0, 0, -0],\n\t[0, 0, 0, 1]\n], "red": [[-0,0,0,0]]}\n'
    )
    rollover = (
        b'{"blue":[],"red":[' + (blank + b",") * 8191
        + b"[0,0,0,-" + str(1 << 1024).encode("ascii") + b"]]}"
    )
    excess = b'{"red":[],"blue":[' + (blank + b",") * 16384 + blank + b"]}"

    return (
        ("empty", b'{"blue":[],"red":[]}', {"blue": [], "red": []}),
        ("limits", limits, {
            "red": [[0, -1000000, 0, 1000000], [0, 0, 0, 1]],
            "blue": [[0, 0, 0, 0]],
        }),
        ("pulses", pulses, {
            "red": [[0, 0, -int(i % 256 == 255), 0] for i in range(16384)],
            "blue": [[0, int(i % 128 == 0), 0, 0] for i in range(16384)],
        }),
        ("shift", shift, {
            "blue": [[0, 0, 0, 0] for _ in range(4095)] + [[-1, 0, 0, 0], [0, 0, 0, 1]],
            "red": [[0, 0, 0, 0]],
        }),
        ("padding", b'{"red":[[0,-00,0,0]],"blue":[]}', None),
        ("unfinished", b'{"red":[],"blue":[[0,0,-0,0]}', None),
        ("rollover", rollover, None),
        ("excess", excess, None),
    )
