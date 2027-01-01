"""Tests for paired frame counters sampled once per tick.

Each source gives a cumulative score across ticks x. The counters
report integer frame labels, including negative labels before frame
zero. A reverse transport can jump past several labels in one tick.
"""


def _tri(n):
    return n*(n+1)//2


def _matched(m):
    # Each three ticks advance seven frames. The two phases agree only
    # at x=3*j+1 and 3*j+2. On both ticks the drift from 2*x-1 is j+1.
    # A full pair scores (6*i-1)*i^2 with i=j+1. The last pair is partial.
    source = ("sum((x + 1) * (((7*x - 1)//3) - 2*x + 1)**2 for x in range(n)"
              " if (7*x - 1)//3 == (14*x + 1)//6)")
    score = 6*_tri(m)**2 - m*(m+1)*(2*m+1)//6 + (3*m+2)*(m+1)**2
    return "Matched frames with a partial pair", source, {"n": 3*m+2}, score


def _reverse(m):
    # On mismatches, cube the signed drift from -3*x. Ticks 4*j
    # and 4*j+3 disagree, with drifts j-1 and j. Including the last
    # tick 4*m gives the cubes of 0..m-1 twice and one extra -1.
    # The other ticks deduct (4*j+1)+(4*j+2) per full block.
    source = ("sum((((-11*x - 1)//4) + 3*x)**3 if (-11*x - 1)//4 != "
              "(-22*x + 3)//8 else -x for x in range(n))")
    score = 2*_tri(m-1)**2 - 1 - m*(4*m-1)
    return "Reverse jumps across negative labels", source, {"n": 4*m+1}, score


def _cross(t, m):
    # Opposite transports jump from (-2,2) to (0,-1) at tick t.
    # Each earlier tick costs one. Afterwards, pairs of left labels
    # 5*j, 5*j+3 contribute their squares, or 50*j^2+30*j+9.
    source = ("sum(((5*x - start)//2)**2 if (5*x - start)//2 > "
              "(end - 7*x)//3 else 1 for x in range(n))")
    params = {"n": t+2*m, "start": 5*t-1, "end": 7*t-1}
    score = t + 50*(m-1)*m*(2*m-1)//6 + 30*_tri(m-1) + 9*m
    return "Passing without a tied frame", source, params, score


def _slip(k):
    # The right schedule differs before rounding by (x-3*k)/(9*k).
    # It overtakes at x >= 6*k, 9*k or 12*k for residues 1, 2 or 0
    # modulo 3 respectively. The score is the left label minus the tick.
    # For x=3*j+1 it is 2*j, for 3*j+2 it is 2*j+1. Only the last
    # sample qualifies in residue zero.
    source = ("sum(((5*x)//3) - x for x in range(n) if "
              "(5*x)//3 < (rate*x - lag)//period)")
    params = {"n": 12*k+1, "rate": 15*k+1, "lag": 3*k, "period": 9*k}
    score = 2*k*(6*k-1) + 7*k*k + 8*k
    return "A slip on the final tick", source, params, score


def _retakes():
    # Award tick number plus one for staying behind or level, else
    # deduct two. The real lines cross at tick 21. Of ticks 22..37
    # only 26, 31, 33 and 36 have the left label strictly ahead.
    source = ("sum(x + 1 if (13*x - 8)//5 <= (18*x - 7)//7 "
              "else -2 for x in range(n))")
    score = _tri(38) - (29+34+36+39)
    return "Four retakes after overtaking", source, {"n": 38}, score


def _plateau(d):
    # Both labels drop about two frames per tick. After adding 2*x,
    # the left label is 0 for d ticks and -1 for the next d. The right
    # label is negative throughout, tying at -1 for the second block.
    # From tick 2*d it is nonnegative and the left stays negative.
    # The tick weights are therefore multiplied by 1, 2 and 0.
    source = ("sum((x + 1) * (1 - ((lead - fast*x)//period) - 2*x) "
              "for x in range(n) if (lead - fast*x)//period >= "
              "(-slow*x - reset)//clock)")
    clock = d+7
    params = {"n": 3*d, "lead": d-1, "fast": 2*d+1, "period": d,
              "slow": 2*clock-1, "reset": 2*d, "clock": clock}
    return "Long tie on two reverse clocks", source, params, 2*_tri(2*d)-_tri(d)


def cases():
    return (
        _matched(10**14+7),
        _reverse(10**13+13),
        _cross(123456789012345, 2*10**14),
        _slip(6*10**13),
        _retakes(),
        _plateau(10**15//3-4),
    )
