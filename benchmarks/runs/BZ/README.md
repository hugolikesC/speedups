# Irrigation meter

`cases(seed)["irrigation-meter"]` returns `(spec, requests)`. A meter on a
shared pipe emits a pulse for each whole litre delivered. A symbol is a
three-bit mask of open valves. Bits 0, 1 and 2 select fixed flows drawn
once per case from 7–17, 19–31 and 37–58 litres per minute, respectively.
Open flows add. Mask 0 stops delivery and preserves the unfinished litre.

A request `(start, runs)` describes an independent window. The start state
is the unfinished volume in sixtieths of a litre, from 0 to 59. Each run
is `(mask, seconds)`. For combined flow `r`, each second adds `r` units.
The tables in `spec = (nexts, costs)` store the remainder and quotient
of `(state + r) / 60`, respectively. The reply is `(final_state, pulses)`.

The generator uses a local seeded random stream for 72–96 windows lasting
30–150 whole minutes each. Watering intervals of 90–360 seconds alternate
with 240–1200 seconds of soaking, clipped at the window boundary. The first
window starts empty with a zero-second delay. Later windows start partway
through a litre with a delay of up to 240 seconds. Each complete pair takes
at least 330 seconds, so even with the delay and a partial pair there are
at most 57 runs per window. Total duration is 129,600–864,000 seconds.

## Specialist

`special(spec)` recovers each flow from row zero as
`60 * costs[0][mask] + nexts[0][mask]`. Every transition conserves volume,
so summing over the window gives

```
60 * pulses + final_state = start + sum(flow[mask] * seconds)
```

One final `divmod` determines both outputs. For example, with flows
`(12, 24, 48)`, the request `(59, ((1, 2), (0, 300), (7, 3)))` delivers
`59 + 2*12 + 300*0 + 3*84 = 335` units including the initial residue.
The reply is `(35, 5)`.

Setup takes O(M) time and space for M symbols. Each request takes O(R)
integer operations for R runs and a constant number of working integers.
Integer sizes grow with total volume. No request history is retained.
This shortcut requires the specified additive flow and whole-litre carry
rule. A reset or a state-dependent flow would invalidate the identity.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or newer.
The checks walk both generated samples (seeds 1 and 2) one second at a
time. For very large counts they verify a full minute's return to the
starting state using the tables, then skip repeated minutes.
