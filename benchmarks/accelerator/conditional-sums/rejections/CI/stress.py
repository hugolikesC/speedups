"""Invalid and corrected integer quotes for a booking window and launch credits."""


_WINDOW = "sum((fee + 2*x if a*x*x + b*x + c <= 0 else fee + 9) for x in range(n))"
_LAUNCH = "sum((200 + x if lead*x*x + rise*x + bias < 0 else -1000000) for x in range(n))"


def cases():
    window = dict(n=10, fee=1000000, a=1, b=-8, c=12)
    launch = dict(n=7, lead=-(10**30), rise=10**30, bias=0)
    return (
        ("boolean_stop", _WINDOW, dict(window, n=True)),
        ("excess_stop", _WINDOW, dict(window, n=10**15 + 1)),
        ("fractional_fee", _WINDOW, dict(window, fee=125.5)),
        ("excess_fee", _WINDOW, dict(window, fee=1000001)),
        ("low_coefficient", _LAUNCH, dict(launch, lead=-(10**30) - 1)),
        (
            "fractional_literal",
            "sum((200.5 + x if lead*x*x + rise*x + bias < 0 else -1000000) for x in range(n))",
            launch.copy(),
        ),
        (
            "excess_credit",
            "sum((200 + x if lead*x*x + rise*x + bias < 0 else -1000001) for x in range(n))",
            launch.copy(),
        ),
        (
            "true_division",
            "sum((200 + x / 2 if lead*x*x + rise*x + bias < 0 else -1000000) for x in range(n))",
            launch.copy(),
        ),
    )


def positive():
    return (
        ("booking_window", _WINDOW, dict(n=10, fee=1000000, a=1, b=-8, c=12), 10000085),
        ("launch_credits", _LAUNCH, dict(n=7, lead=-(10**30), rise=10**30, bias=0), -1998980),
    )
