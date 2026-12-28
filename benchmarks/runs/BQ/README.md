# Device power budget

A synthetic device draws energy from a per-tick allowance `A` and can spend
saved credit on bursts. The state is the credit balance `s` from 0 to capacity
`C`. Each request starts with its own balance and zero energy used.

- Symbols 0 through 6 request `1, A//2, A-1, A, A+1, A+3, 2*A+1` energy
  units per tick, respectively. For demand `d`, a tick consumes
  `u = min(d, s + A)` and leaves `min(C, s + A - u)` credit.
- Symbol 7 resets the governor. Each reset tick consumes `A` and restores
  full credit. A zero count always does nothing.

`cases(seed)["device-power-budget"]` returns `(spec, requests)`. The spec
contains the next-state and energy tables indexed by state and symbol.
Each sample uses `C` from 60 to 92 and `A` from 5 to 10. Its 72–92 requests
each have 8–16 sustained loads of 220–620 ticks, with occasional single
resets or short loads of 1–24 ticks.

## Evaluating a request

`special(spec).apply((start, runs))` processes the `(symbol, count)` pairs
in order and returns `(final_credit, total_energy)`. Counts may range from
0 to `2**63 - 1`, and runs may be empty.

A load shifts credit by `A - d`, clipped to the interval `[0, C]`. Reset
acts like a shift of `C`. Adding the next states at 0 and C and subtracting
C recovers the shift, since at least one endpoint stays fixed. After C
ticks any nonzero shift reaches its corresponding endpoint.

For each run, charge the zero-credit cost per tick. A draining load also
uses exactly the credit lost over the run, including a partially funded
last burst. All other modes have constant cost. This rule depends on the
device model and does not apply to arbitrary transition tables.

For M symbols, construction takes O(M) time and space. An R-run request
takes O(R) arithmetic operations and O(1) auxiliary integers. Python
integers preserve the exact total, with storage and arithmetic costs that
depend on its bit length.

## Example and replay

With `C = 7` and `A = 5`, the request
`(2, ((1, 2), (5, 3), (7, 1), (4, 2)))` moves through balances 7, 0, 7,
and 5 at the run boundaries. Energy use is `4 + 22 + 5 + 12`, so the
reply is `(5, 43)`.

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
The check replays both samples tick by tick and tests empty requests,
saturation boundaries, maximum counts, interleaved engines and saved replies.
