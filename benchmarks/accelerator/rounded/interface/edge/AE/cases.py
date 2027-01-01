"""Cable lengths for auditorium seats, including aisle routing and width ties."""


def cases():
    """Compare full rows, side feeds and savings against a rectangular plan."""
    rows = dict(n=9, front=24, span=8, spare=2, taper=2, lead=150, pitch=85)
    aisle = dict(n=7, front=22, span=6, spare=3, taper=3, lead=190, pitch=88, half=26)
    trim = dict(n=21, bias=-1, span=10**15, taper=5*10**14, lead=207, pitch=91)

    # A seat fits when the remaining width is exactly one seat wide.
    straight = sum(((194 - 2*i) // 8) * (150 + 85*i) for i in range(9))
    # Each lead also crosses 52 cm per seat between it and the aisle.
    side = sum(190 + 88*i + 52*j for i in range(7) for j in range((135 - 3*i) // 6))
    # Just below each whole width, an even row loses one more seat.
    change = -sum((1 + i//2) * (207 + 91*i) for i in range(21))

    return (
        ("Exact seat width ties",
         "sum((lead+x*pitch)*((front*span+spare-x*taper)//span) for x in range(n))",
         rows, straight),
        ("Side feeds with equivalent seat counts",
         "sum((front+(spare-x*taper)//span)*(lead+pitch*x+half*"
         "(front-1+(spare+(-taper)*x)//span)) for x in range(n))",
         aisle, side),
        ("Signed cable change just below a whole seat",
         "sum((lead+pitch*x)*((bias-taper*x)//span) for x in range(n))",
         trim, change),
        ("Two width offsets differing by one",
         "sum(lead*((front*span+spare-x*taper)//span)+"
         "pitch*x*((front*span+spare-x*taper-1)//span) for x in range(n))",
         rows.copy(), None),
        ("Quadratic width before rounding",
         "sum((lead+pitch*x)*((front*span+spare-taper*x*x)//span) for x in range(n))",
         rows.copy(), None),
        ("Cubic lead multiplied by a seat count",
         "sum((front+(spare-taper*x)//span)*(lead+pitch*x**3) for x in range(n))",
         rows.copy(), None),
    )
