"""Whole cycles of integer remainders, with offsets on both sides of zero."""


def cases():
    # A dial moves backwards by 37 ticks per reading. Each 61 readings
    # visit all marks since 37 and 61 are coprime. After centering the
    # tick error on mark 30 the signed cubes cancel in pairs.
    dial = (
        "Cubic error on a reversing dial",
        "sum((-37 * x - 14 - teeth * ((-37 * x - 14) // teeth) - 30)**3 for x in range(n))",
        {"n": 61*16_000_000_000_000, "teeth": 61},
        0,
    )

    # Consecutive Fibonacci numbers give a coprime step and turn size.
    # The signed whole turns equal (raw ticks - remaining ticks)/turn.
    # Both x and the remainders sum to turn*(turn-1)/2 over a cycle.
    step, turn = 498_454_011_879_264, 806_515_533_049_393
    phase = 1-turn
    turns = (
        "One long revolution schedule",
        "sum((step * x + phase) // turn for x in range(n))",
        {"n": turn, "step": step, "phase": phase, "turn": turn},
        (step-1)*(turn-1)//2 + phase,
    )

    # A feed advances 144 dots on a 960-dot repeat. Starting 143 dots
    # back leaves mark 1 modulo gcd(144,960) = 48. One 20-step cycle
    # visits 1+48j for j=0..19. The sums of j and j^2 are 190 and 2470.
    # Stop one reading early, omitting the mark (-144-143) mod 960.
    blocks = 31_000_000_000_000
    feed = (
        "Squared dot offsets before the final mark",
        "sum((144 * x - 143 - pitch * ((144 * x - 143) // pitch))**2 for x in range(n))",
        {"n": 20*blocks-1, "pitch": 960},
        blocks*(20 + 96*190 + 48**2*2470) - 673**2,
    )

    # Weight completed wraps of a scan by sample index. For d=a^2+1,
    # the remainder map r(x)=a*x mod d permutes 1..d-1 and applying it
    # twice gives d-x. Relabeling S=sum(x*r(x)) by this permutation
    # yields S=sum(r(x)*(d-x)), hence 4S=d^2(d-1). The desired count
    # is (a*sum(x^2)-S)/d.
    a = 30_000_000
    d = a*a+1
    scan = (
        "Index weighted scan wraps",
        "sum(x * ((stride * x) // cycle) for x in range(n))",
        {"n": d, "stride": a, "cycle": d},
        (d-1)*(2*a*(2*d-1)-3*d)//12,
    )

    # Each scan adds one sample. Block j exposes j layers, so compare
    # j(j-1) ordered pairs at all x+1 samples. The negative quotient is
    # -j, including the last scan of the block. Within block j the sum
    # of sample counts is span*((2j-1)*span+1)/2.
    count, span = 1_000_000_000, 999_983
    first = count*(count+1)//2
    second = first*(2*count+1)//3
    third = first*first
    layers = (
        "Layer checks at exact block boundaries",
        "sum((x + 1) * ((-x - 1) // span) * (((-x - 1) // span) + 1) for x in range(n))",
        {"n": count*span, "span": span},
        span*(2*span*(third-second) + (1-span)*(second-first))//2,
    )

    # A seven-tick counter starts one tick behind. With stride 7k+1
    # its first reading is -1. The rest are k, 2k, ..., 6k whole turns.
    # The cubic total therefore differs by one from k^3*(1+...+6)^2.
    k = 142_857_142_857_142
    counter = (
        "A single negative turn before wrap",
        "sum(((stride * x - 1) // 7)**3 for x in range(n))",
        {"n": 7, "stride": 7*k+1},
        441*k**3 - 1,
    )
    return dial, turns, feed, scan, layers, counter
