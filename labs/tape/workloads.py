"""Deterministic binary tape workloads and independent finite endpoint formulas.

The head starts at zero. Input is a physical left-to-right string at offset.
A state row has the actions on 0 then 1, each a write bit, movement and
destination. The last move into Z counts. The reported interval includes the
entire seed, every visited position and the final landing cell.

The endpoint functions use the construction of each workload. None dispatches
a transition table. Pass summary=True to expected() to omit the full tape
string for a large run. This avoids building a string proportional to the
length of an output stream.

>>> expected(cases(7)[2])
Endpoint(steps=7, state='A', head=-1, low=-2, high=1, ones=4, tape='1111')
>>> expected(cases(16)[3])
Endpoint(steps=16, state='A', head=0, low=-2, high=3, ones=3, tape='001011')
>>> expected(cases(2000)[-1], summary=True)
Endpoint(steps=1019, state='Z', head=1019, low=0, high=1019, ones=762, tape='-')
"""
from dataclasses import dataclass
from math import isqrt


@dataclass(frozen=True)
class Workload:
    name: str
    table: str
    bits: str
    offset: int
    start: str
    steps: int


@dataclass(frozen=True)
class Endpoint:
    steps: int
    state: str
    head: int
    low: int
    high: int
    ones: int
    tape: str


def _sequence(n):
    """Small deterministic generator, with a fixed seed for every invocation."""
    x = 1729
    for _ in range(n):
        x = (1664525*x + 1013904223) & 0xffffffff
        yield x


_PAYLOAD = ''.join(str(x >> 31) for x in _sequence(509))
_PAIRS = ''.join('1'+d for d in _PAYLOAD)
_LENGTHS = tuple(1 + (x >> 16) % 17 for x in _sequence(89))
_RUNS = ''.join('1'*size+'0' for size in _LENGTHS)


def cases(steps: int = 1_000_000) -> list[Workload]:
    """Return fresh fixtures with a common raw transition budget."""
    if type(steps) is not int or steps < 0:
        raise ValueError('steps must be a nonnegative integer')
    return [
        # Preserve the seed and stream to the right over blank cells.
        Workload('right-scan', '0RA1RA', '1011001110101', -3, 'A', steps),
        # Write 10110 repeatedly while moving left, one cell per transition.
        Workload('left-pattern', '1LB1LB_0LC0LC_1LD1LD_1LE1LE_0LA0LA',
                 '0', 0, 'A', steps),
        # Paint the first blank at each end of a growing interval, then turn.
        Workload('growing-sweep', '1LB1RA_1RA1LB', '0', 0, 'A', steps),
        # Increment a little-endian integer. Each digit is a marker and a bit.
        Workload('binary-increment', '1RB1RB_1LC0RA_0RE1LD_0LC1LC_0RA1RA',
                 '0', 0, 'A', steps),
        # Read a mixed sequence of marked bits in both directions.
        Workload('mixed-sweep', '0LC1RB_0RA1RA_0LD1LD_0RB1LC',
                 '00'+_PAIRS+'0', -2, 'A', steps),
        # Visit each run forwards, backwards and forwards, then rewind once.
        Workload('short-runs', '0LB1RA_0RC1LB_0RD1RC_0LE1RA_0LF1LE_0RG1LE_0RD1RD',
                 '00'+_RUNS+'0', -2, 'D', steps),
        # Replace each marked bit by the parity of the original prefix.
        Workload('prefix-xor', '0RZ1RC_0RZ1RD_0RA1RB_1RB0RA',
                 _PAIRS, 0, 'A', steps),
    ]


def _result(steps, state, head, low, high, tape, summary=False):
    if len(tape) != high-low+1 or not low <= head <= high:
        raise ArithmeticError('invalid expected span')
    return Endpoint(steps, state, head, low, high, tape.count('1'), '-' if summary else tape)


def _growth(t, summary):
    if not t:
        return _result(0, 'A', 0, 0, 0, '0', summary)
    # The m-th extension occurs at 1 + m(m-1)/2. The next extension is
    # exactly m steps later. Between these events the head moves in a line.
    m = (1 + isqrt(1 + 8*(t-1))) // 2
    r = t - 1 - m*(m-1)//2
    left, right = -(m//2), (m-1)//2
    if m % 2:
        state, p = 'B', right-1-r
    else:
        state, p = 'A', left+1+r
    lo, hi = min(left, p), max(right, p)
    if summary:
        return Endpoint(t, state, p, lo, hi, m, '-')
    tape = '0'*(left-lo) + '1'*m + '0'*(hi-right)
    return _result(t, state, p, lo, hi, tape)


def _increment(t, summary):
    # A trailing run of length a requires a+1 digits in each direction
    # and two steps to turn on the left sentinel. The cost is 4a+6.
    # Over n increments the total number of erased ones is n-popcount(n).
    def clock(n):
        return 10*n - 4*n.bit_count()

    # A completed increment costs at least six steps. The population
    # correction is at most four times the resulting bit length.
    n, upper = t//10, (t + 4*(t//6).bit_length())//10+1
    while n+1 < upper:
        middle = (n+upper)//2
        if clock(middle) <= t:
            n = middle
        else:
            upper = middle
    r = t-clock(n)
    a = (n ^ (n+1)).bit_length()-1
    outward = 2*(a+1)
    count = n.bit_length()
    lo, hi = (-2 if n else 0), max(0, 2*count-1)
    if r < outward:
        # Completed pairs have cleared their low ones. The current marker
        # is present as soon as the first step of its pair has occurred.
        i, half = divmod(r, 2)
        value, count = n ^ ((1 << i)-1), max(count, i+half)
        state, p = 'AB'[half], r
        hi = max(hi, p)
    else:
        value, count = n+1, (n+1).bit_length()
        u = r-outward
        if u <= outward:
            state, p = 'CD'[u % 2], 2*a-u
        else:
            state, p = 'E', -1
        lo, hi = min(lo, max(-2, 2*a-u)), max(hi, 2*a+1)
    if summary:
        return Endpoint(t, state, p, lo, hi, count+value.bit_count(), '-')
    pairs = ''.join('1'+str((value >> i) & 1) for i in range(count))
    tape = ('0'*(-lo) + pairs).ljust(hi-lo+1, '0')
    return _result(t, state, p, lo, hi, tape)


def _mixed(case, summary):
    # Out to the right sentinel, back two cells beyond the origin, then
    # forward twice. The sequence itself is unchanged throughout.
    size = len(_PAIRS)
    phase = case.steps % (2*size+4)
    if phase <= size:
        state, p = 'AB'[phase % 2], phase
    elif phase == 2*size+3:
        state, p = 'B', -1
    else:
        back = phase-size-1
        state, p = 'CD'[back % 2], size-1-back
    return _result(case.steps, state, p, -2, size, case.bits, summary)


def _short_runs(case, summary):
    # Each run plus its trailing zero occupies three equal intervals.
    # The last double zero begins one rewind across the whole message.
    size = len(_RUNS)
    phase = case.steps % (4*size+4)
    if phase < 3*size:
        start = 0
        for length in _LENGTHS:
            if phase < 3*(start+length+1):
                break
            start += length+1
        leg, i = divmod(phase-3*start, length+1)
        if leg == 0:
            state, p = ('D' if i == 0 else 'A'), start+i
        elif leg == 1:
            state, p = 'B', start+length-1-i
        else:
            state, p = 'C', start+i
    else:
        u = phase-3*size
        if u == 0:
            state, p = 'D', size
        elif u == size+3:
            state, p = 'G', -1
        else:
            p = size-u
            state = 'E' if u == 1 or case.bits[p+1-case.offset] == '1' else 'F'
    return _result(case.steps, state, p, -2, size, case.bits, summary)


def _prefix_xor(t, summary):
    # A complete digit costs two steps. The first unmarked cell costs one
    # more step and halts. An odd partial step only crosses a marker.
    limit = len(_PAIRS)+1
    used = min(t, limit)
    done = used//2
    parity, ones, output = 0, len(_PAYLOAD), []
    for i in range(done):
        parity ^= int(_PAYLOAD[i])
        ones += parity
        if not summary:
            output.append('1'+str(parity))
    if used == limit:
        state = 'Z'
    else:
        state = ('CD' if used % 2 else 'AB')[parity]
    hi = max(used, len(_PAIRS)-1)
    if summary:
        return Endpoint(used, state, used, 0, hi, ones+_PAYLOAD.count('1', done), '-')
    tape = (''.join(output) + _PAIRS[2*done:]).ljust(hi+1, '0')
    return _result(used, state, used, 0, hi, tape)


def expected(case: Workload, *, summary: bool = False) -> Endpoint:
    """Return all fields at the requested budget or an earlier stop.

    In summary mode tape is '-' and the output span need not be materialized.
    The other fields are identical in both modes.
    """
    t = case.steps
    if case not in cases(t):
        raise ValueError('no formula for this custom workload')
    if case.name == 'right-scan':
        hi = max(t, case.offset+len(case.bits)-1)
        if summary:
            return Endpoint(t, 'A', t, case.offset, hi, case.bits.count('1'), '-')
        return _result(t, 'A', t, case.offset, hi, case.bits.ljust(hi-case.offset+1, '0'))
    if case.name == 'left-pattern':
        q, r = divmod(t, 5)
        if summary:
            ones = 3*q + '10110'[:r].count('1')
            return Endpoint(t, 'ABCDE'[r], -t, -t, 0, ones, '-')
        stream = '10110'*q + '10110'[:r]
        return _result(t, 'ABCDE'[r], -t, -t, 0, '0'+stream[::-1])
    if case.name == 'growing-sweep':
        return _growth(t, summary)
    if case.name == 'binary-increment':
        return _increment(t, summary)
    if case.name == 'mixed-sweep':
        return _mixed(case, summary)
    if case.name == 'short-runs':
        return _short_runs(case, summary)
    if case.name == 'prefix-xor':
        return _prefix_xor(t, summary)
    raise ValueError('missing workload formula')
