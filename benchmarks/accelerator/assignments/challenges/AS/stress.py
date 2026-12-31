"""Exact affine controls for wide simultaneous updates."""


def _row(offset=0, **weights):
    return tuple(weights.get(name, 0) for name in "abcdefghij") + (offset,)


def cases():
    ten = tuple("abcdefghij")
    return (
        (
            "offset",
            "left,right=left--7,right+left\n"
            "right -= left\n"
            "left *= -1",
            ("left", "right"),
            ((-1, 0, -7), (0, 1, -7)),
        ),
        (
            "discard",
            "count, packed, scrap = packed - scrap, count + scrap, count - packed\n"
            "scrap *= 4 - 2 * 2\n"
            "packed -= (count - (-2 * scrap)) * -3",
            ("count", "packed", "scrap"),
            ((0, 1, -1, 0), (1, 3, -2, 0), (0, 0, 0, 0)),
        ),
        (
            "brackets",
            "delta = (x - (y - z)) * (3 - 5) - -2\n"
            "z = 7 - (delta - x)",
            ("x", "y", "z", "delta"),
            ((1, 0, 0, 0, 0), (0, 1, 0, 0, 0), (3, -2, 2, 0, 5), (-2, 2, -2, 0, 2)),
        ),
        (
            "butterfly",
            "a,j,b,i,c,h,d,g,e,f = a+j,a-j,b+i,b-i,c+h,c-h,d+g,d-g,e+f,e-f",
            ten,
            (
                _row(a=1, j=1), _row(b=1, i=1), _row(c=1, h=1), _row(d=1, g=1),
                _row(e=1, f=1), _row(e=1, f=-1), _row(d=1, g=-1), _row(c=1, h=-1),
                _row(b=1, i=-1), _row(a=1, j=-1),
            ),
        ),
        (
            "prefixes",
            "a,b,c,d,e,f,g,h,i,j = a,a+b,a+b+c,a+b+c+d,a+b+c+d+e,"
            "f,f+g,f+g+h,f+g+h+i,f+g+h+i+j\n"
            "a,b,c,d,e,f,g,h,i,j = e+j,b-a,c-b,d-c,e-d,e-j,g-f,h-g,i-h,j-i",
            ten,
            (
                _row(a=1, b=1, c=1, d=1, e=1, f=1, g=1, h=1, i=1, j=1),
                _row(b=1), _row(c=1), _row(d=1), _row(e=1),
                _row(a=1, b=1, c=1, d=1, e=1, f=-1, g=-1, h=-1, i=-1, j=-1),
                _row(g=1), _row(h=1), _row(i=1), _row(j=1),
            ),
        ),
        (
            "suffixes",
            "q10,q20,q30,q40,q50,q1,q2,q3,q4,q5 = "
            "0,1,2,3,4,q10+q50,q10-q20,q20+q30,q30-q40,q40+q50",
            ("q1", "q10", "q2", "q20", "q3", "q30", "q4", "q40", "q5", "q50"),
            (
                (0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 1, 0, -1, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
                (0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2),
                (0, 0, 0, 0, 0, 1, 0, -1, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3),
                (0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4),
            ),
        ),
        (
            "limits",
            "a,b,c,d,e,f,g,h,i,j = (1000000-1)*a+a, -1000000*b+1000000,"
            "c*(500000-500001), d*0-1000000, e-e+5, f*(3-(2-1)),"
            "g*(1000000*1000000*1000000*1000000)-g*(1000000*1000000*1000000*1000000-1),"
            "-2*(h+2), (i--1)*-3, (j-a)+(a-j)+1",
            ten,
            (
                _row(a=1_000_000), _row(1_000_000, b=-1_000_000), _row(c=-1),
                _row(-1_000_000), _row(5), _row(f=2), _row(g=1),
                _row(-4, h=-2), _row(-3, i=-3), _row(1),
            ),
        ),
        (
            "reference",
            "a += j\nb -= j\nc += j\nd -= j\ne += j\nf -= j\ng += j\nh -= j\ni += j\n"
            "j += 8\n"
            "a,b,c,d,e,f,g,h,i,j = a-j,b+j,c-j,d+j,e-j,f+j,g-j,h+j,i-j,a+b\n"
            "j -= 1",
            ten,
            (
                _row(-8, a=1), _row(8, b=1), _row(-8, c=1), _row(8, d=1),
                _row(-8, e=1), _row(8, f=1), _row(-8, g=1), _row(8, h=1),
                _row(-8, i=1), _row(-1, a=1, b=1),
            ),
        ),
    )
