"""Complete input streams and expected compact answer streams."""


def cases():
    stock = (
        b'\t [ "sum" ,  "sum(   row[0] * ( row[1] - row[2] )  for   row  in   bins )" ,'
        b'\t{ "bins" : [ [3,5,7,0],  [3,5,7,0],\t[-2,1,4,0], [1,9,0,1] ] } ]   '
    )
    tiers = (
        b'  ["ranges",\t"sum( 2*i - j  for   i in range( n )  for j  in range( i + 1 ) )",'
        b' { "n" \t:  4 }] \t'
    )
    switch = (
        b' [\t"step", "",  [ [3, -2] , [ [[0,1,1], [1,0,-1]] ,\t'
        b'[[1,0,2], [0,1,3]] ], 3 ] ]'
    )
    belt = (
        b'["walk"  , "",\t[[1,2,1], [4,-3,8], [ [0,0], [0,4],\t[2,3], [0,4] ]] ]\t'
    )
    tabs = b'\r\n'.join((stock, tiers, switch, belt)) + b'\r\n'
    tabs_out = b'3\n30\n[6,0]\n[[0,0],[2,6],[1,13],[2,6]]\n'

    loop = b'\t["walk","",[[0],[-1000000],[[0,1000000000000000],[0,1],[0,0]]]]'
    slots = (
        b'[ "ranges" , "sum(k-i+j   for i in range(n) for j in range(i)'
        b'  for k in range(i  + j +  1))" , {"n":3} ]'
    )
    invoice = (
        b'["sum","sum(p[1]*(q[2]-p[3])  for p in plans   for q in rates '
        b' if   q[0]  ==  p[0])", {"plans" : [[2,4,0,1],[1,-2,0,3],[3,0,1,2]],'
        b' \t"rates" : [[2,0,6,0],[2,0,6,0],[1,0,-2,0]]}]'
    )
    counter = b' [ "step", "", [[-7],\t[[[1, 1000000]]], 1000000000000000] ]'
    nofinal = b'\n'.join((loop, slots, invoice, counter))
    nofinal_out = (
        b'[[0,-1000000000000000000000],[0,-1000000],[0,0]]\n'
        b'-2\n50\n[999999999999999999993]\n'
    )

    hold = b'\t["step","",[[2,-5], [[[1,0,0],[0,1,0]]], 0]] \t'
    empty = b' [ "walk", "", [ [0],  [3], [  ] ] ]'
    full = (hold + b'\n' + empty + b'\n') * 64
    pad = b' \t' * 4096
    series = b'["ranges", "sum( i\\u0020for i in range( n ) )",' + pad + b'{"n":1000000000000000}]'
    zero = b'["ranges","sum(j for i in range(n)  for j in range(i+1))", {"n":0}]'
    wide = series + b'\r\n' + zero
    wide_out = b'499999999999999500000000000000\n0\n'

    # Whitespace inside the source field changes its value.
    blank = b'\r\n'.join((stock, switch, b'["step"," ",[[1],[[[1,0]]],1]]')) + b'\r\n'
    # Extra JSON after a perfectly valid command on the same line.
    extra = b'\n'.join((tiers, belt, hold + b'\t 0'))
    broken = b'["walk", "", [[0], [-\t1], [[0,1]]]]\n'
    negative = b'\t[ "step" , "",  [[1], [[[1,1]]], \t-1 ] ]\r\n'

    return (
        ("tabs", tabs, tabs_out),
        ("nofinal", nofinal, nofinal_out),
        ("full", full, b'[2,-5]\n[]\n' * 64),
        ("wide", wide, wide_out),
        ("blank", blank, None),
        ("extra", extra, None),
        ("broken", broken, None),
        ("negative", negative, None),
    )
