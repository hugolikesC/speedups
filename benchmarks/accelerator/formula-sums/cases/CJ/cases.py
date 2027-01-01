"""A packet counter sampled at integer ticks x.

The byte balance starts at a signed phase relative to a packet boundary.
A negative balance represents a shortfall. The signed packet count rounds
down, so even one missing byte beyond a full packet changes the count.
"""


def _drain(p):
    # A buffer starts one byte short and loses p-1 bytes per tick.
    # The packet count is -x + floor((x-1)/p), hence -x except for
    # counts -1 and -p at ticks 0 and p+1. Weight the squared deficit
    # by the sample number. Interior ticks contribute sum(x^3+x^2).
    pairs = p * (p + 1) // 2
    want = 1 + pairs**2 + pairs * (2*p + 1) // 3 + (p + 2) * p**2
    return ("Buffer draining just below one packet per tick",
            "sum((x + 1) * ((phase - drain * x) // packet)**2 for x in range(n))",
            dict(n=p+2, phase=-1, drain=p-1, packet=p), want)


def _remainders(cycles):
    # Cube the number of bytes above the preceding packet multiple.
    # A stride of 17 visits every residue modulo 29 once per cycle.
    # The extra four ticks repeat 12, 0, 17, 5 from the opening cycle.
    want = cycles * (28 * 29 // 2)**2 + 12**3 + 17**3 + 5**3
    return ("Partial packet after a negative starting balance",
            "sum((17 * x + phase - 29 * ((17 * x + phase) // 29))**3 for x in range(n))",
            dict(n=29*cycles+4, phase=-46), want)


def _mirror(n):
    # Score one point per sample plus a signed imbalance q*(q^2+1)
    # for packet count q. For even n, choose the phase so byte balances
    # at x and n-1-x sum to packet-1. For any integer b, the two counts
    # at b and packet-1-b are exact opposites, including at boundaries.
    packet = 1_000_002
    stride = 73
    phase = (packet - 1 - stride * (n - 1)) // 2
    return ("Opposite packet counts around the reference tick",
            "sum(1 + ((stride * x + phase) // packet) * "
            "(((stride * x + phase) // packet)**2 + 1) for x in range(n))",
            dict(n=n, stride=stride, phase=phase, packet=packet), n)


def cases():
    # At the first sample the debt exceeds one packet by one byte.
    # The signed cubic penalty retains the sign of the count, -2.
    debt = ("One byte past a full packet of debt",
            "sum(((x + phase) // packet)**3 for x in range(n))",
            dict(n=1, phase=-10**15, packet=10**15-1), -8)

    # With three incoming bytes per tick and five bytes per packet,
    # count each tick's signed balance in packets times its sample number.
    # The counts are -2, -1, -1, 0, 0, 1, 2, 2, 3.
    recovery = ("First delivery lands on a negative packet boundary",
                "sum((x + 1) * ((phase + 3 * x) // 5) for x in range(n))",
                dict(n=9, phase=-8), -2-2-3+6+14+16+27)

    # Compare against a target of one packet per tick. Eleven spare
    # bytes cover the first eleven losses of one byte. At tick 12
    # the dividend is 12*10^15 - 1. The final three deficits are one.
    late = ("Last byte missing at a large packet boundary",
            "sum((x + 1) * (x - ((stride * x + phase) // packet))**2 for x in range(n))",
            dict(n=15, stride=10**15-1, phase=11, packet=10**15), 13+14+15)

    return (debt, recovery, late, _drain(10**15-2),
            _remainders(34_000_000_000_000), _mirror(24_000_000_000_000))
