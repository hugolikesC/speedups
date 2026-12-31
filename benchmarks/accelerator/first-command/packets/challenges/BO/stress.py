"""Byte-exact inputs and hand-derived replies for a line-oriented batch."""


def cases():
    padded = (
        b'  [ "sum" , "sum(x[2]*y[3] for x in a for y in b if x[0]==y[0])" , '
        b'{ "a" : [[-3,0,2,0],[-3,0,2,0],[0,0,5,0]], '
        b'"b" : [[-3,0,0,-7],[0,0,0,3],[4,0,0,1]] } ]    ',
        b' [ "ranges", "sum(j-i for i in range(n) for j in range(i+1))", {"n" : 5} ] ',
        b'   ["step", "", [ [9,-4], [[[0,1,2],[1,0,-3]]], 3 ]]  ',
        b' ["walk", "", [[1,2,0], [4,-9,2], [[2,0],[0,4],[1,2],[0,4]]]]    ',
    )
    tail = (
        b' ["walk","",[[0],[-1000000],[[0,1000000000000000],[0,0]]]]  ',
        b'  ["step","",[[1000000,-1000000],[[[0,1,2],[1,0,-3]]],0]] ',
        b'  ["ranges","sum(i for i in range(n))", {"n":0}]   ',
        b' ["sum","sum(x[0]*x[1]+x[2]-x[3] for x in a)",'
        b' {"a":[[1000000,-1000000,0,1]]}]      ',
    )

    # Every stop from 0 through 127 occurs once, in nonmonotone order.
    stops = tuple((37 * i + 41) % 128 for i in range(128))
    rows = tuple(
        b' ' * (n % 7) + b'[ "ranges", "sum(i for i in range(n))", { "n" : %d } ]' % n
        + b' ' * (n % 5) for n in stops
    )
    totals = b''.join(b'%d\n' % (n * (n - 1) // 2) for n in stops)

    # Put a legal gap between tokens across a 32 KiB buffer boundary.
    wide = b' ["walk",' + b' ' * 32768 + b'"", [[0], [0], []]]   '
    crlf = b'\r\n'
    return (
        ("padded", crlf.join(padded) + crlf,
         b'-13\n-20\n[-3,5]\n[[2,0],[1,1],[0,-7],[1,1]]\n'),
        ("tail", crlf.join(tail),
         b'[[0,-1000000000000000000000],[0,0]]\n[1000000,-1000000]\n0\n-1000000000001\n'),
        ("limit", b'\n'.join(rows) + b'\n', totals),
        ("wide", wide, b'[]\n'),
        ("blank", crlf.join((padded[0], b' ' * 17, padded[1])) + crlf, None),
        ("quoted", b' ["step", " ", [[7],[[[1,0]]],0]]  \n' + tail[0] + b'\n', None),
        ("suffix", crlf.join(tail[:3]) + b'    []  ', None),
        ("overflow", crlf.join(rows + (padded[2],)) + crlf, None),
    )
