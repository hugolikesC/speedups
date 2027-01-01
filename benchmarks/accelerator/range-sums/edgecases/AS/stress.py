"""Eight range-reader examples with explicit ordered bounds and syntax trees."""


def cases():
    a, b, c, d, e = (("var", i) for i in range(5))

    # Spell out the left folds in the final expression without parsing it.
    left = a
    for _ in range(8):
        left = ("*", left, a)
    for factor in range(1, 15):
        left = ("*", left, factor)
    right = 15
    for addend in range(16, 24):
        right = ("+", right, addend)

    return (
        ("flat",
         "sum(fee - -7 for day in range(days) for batch in range(copies + 2) "
         "for run in range(3) for tray in range(1) for card in range(4))",
         {"fee": -300, "days": 10**15, "copies": 5},
         (((10**15,), (7, 0), (3, 0, 0), (1, 0, 0, 0), (4, 0, 0, 0, 0)),
          ("-", -300, -7))),

        ("prefix",
         "sum(2*rank-rebate for pallet in range(12) for tray in range(start) "
         "for rank in range(2+3*tray))",
         {"start": 9, "rebate": 17},
         (((12,), (9, 0), (2, 0, 3)), ("-", ("*", 2, c), 17))),

        ("gap",
         "sum((dock - bay) * cost for dock in range(heads) for spare in range(8) "
         "for bay in range(2*dock + 1) for shelf in range(door + 3*dock + bay) "
         "for copy in range(5*bay + 2*shelf + 7))",
         {"cost": -4, "heads": 314159, "door": 9},
         (((314159,), (8, 0), (1, 2, 0), (9, 3, 0, 1), (7, 0, 0, 5, 2)),
          ("*", ("-", a, c), -4))),

        ("empty",
         "sum((owner - rebate) * (0 + place) for owner in range(owners) "
         "for seats in range(0) for place in range(owner + permit))",
         {"owners": 721, "rebate": 0, "permit": 5},
         (((721,), (0, 0), (5, 1, 0)), ("*", ("-", a, 0), ("+", 0, c)))),

        ("spelling",
         "  sum ( (sumrate+inlet)*(before_in-range9)  for  inlet  in  range ( forCount ) "
         "  for  before_in  in  range( inlet + increment ) )  ",
         {"sumrate": -3, "range9": 1000000, "forCount": 34, "increment": 5},
         (((34,), (5, 1)), ("*", ("+", -3, a), ("-", b, 1000000)))),

        ("limits",
         "sum(a+b*c-d*e for a in range(2) for b in range(8*a+u) "
         "for c in range(b+v+2*a+6) for d in range(5*c+a+15+7*a+3*b) "
         "for e in range(1+8*d+8*c+8*b+8*a+cap))",
         {"u": 4, "v": 11, "cap": 999999999999999},
         (((2,), (4, 8), (17, 2, 1), (15, 8, 3, 5), (10**15, 8, 8, 8, 8)),
          ("-", ("+", a, ("*", b, c)), ("*", d, e)))),

        ("grouping",
         "sum((-1000000 - (fee - unit * (j + delta)) - i + 1000000) "
         "for i in range(2) for j in range(i))",
         {"fee": 739, "unit": -31, "delta": -22},
         (((2,), (0, 1)),
          ("+", ("-", ("-", -1000000, ("-", 739, ("*", -31, ("+", b, -22)))), a), 1000000))),

        ("depth",
         "sum(x*x*x*x*x*x*x*x*x*1*2*3*4*5*6*7*8*9*10*11*12*13*14*"
         "(15+16+17+18+19+20+21+22+23) for x in range(peak))",
         {"peak": 10**15},
         (((10**15,),), ("*", left, right))),
    )
