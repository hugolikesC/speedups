# Replaying a rechargeable reading lamp display

A lamp records its operating mode every five minutes. Each log begins with
an integer display reading from 0 through 120. The task is to reconstruct
the final reading for every log in input order. This discrete display model
does not estimate the physical capacity of a particular battery.

| Code | Mode | Change per sample |
|---|---|---:|
| 0 | Standby | 0 |
| 1 | Low brightness | −1 |
| 2 | High brightness | −2 |
| 3 | Standard charging | +3 |
| 4 | Faster charging | +5 |

After **each** sample, clip the reading to the range 0 through 120. Starting
at 119, codes 4, 2 and 0 produce 120, 118 and 118. Clipping just once at the
end would give 120. No single mode forces all starting readings to one value.

## Inputs

`cases(seed)` generates 32 independent logs, each covering six to just under
eight days starting at a random time of day. A simulated day includes an
evening session of 30 to 150 minutes and, with probability two thirds, a
morning session of 15 to 60 minutes. Charging starts late in the evening
every two to four days and lasts one to seven hours. Each session uses one
mode. Idle periods supply standby samples. The schedule is independent of
the starting reading, so a mode can continue after the display saturates.

## Manual calculation

`special` recovers each signed change by adding the transition table's
images of 0 and 120 and subtracting 120. It removes identity samples with
a byte translation, then reads the remaining changes backwards.

Let T be the sum of the suffix already read. Let L and H be the minimum
and maximum suffix sums seen, including zero. Until the answer becomes
constant, this suffix maps an incoming reading x to x + T clipped between
H and 120 + L. Initially that interval is the whole display range.

Prepending a change d shifts the possible inputs to the final clip to
the interval from T + d through 120 + T + d. The intermediate clip can be
omitted here because the final interval lies inside T through 120 + T.
Intersecting the two ranges updates the extrema. If the shifted range
lies entirely at or above the old upper bound, that bound is the answer.
Likewise a range entirely at or below the lower bound fixes the answer
there. Earlier samples cannot affect either result.

Translation reads the entire log and may allocate a temporary byte string
as long as the log. Alternating changes can require the whole reverse
pass too. The rule relies on clipped integer addition with a common capacity.

Run `python3 -B check.py` with Python 3.10 or later for chronological
reference checks, endpoint cases and all individual transitions.
