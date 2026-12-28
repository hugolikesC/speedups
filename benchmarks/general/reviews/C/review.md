# Can a proposed period replace a history table?

**This is a niche optimization.** A plausible repeat length can let a script skip most transitions on its first call. A bad guess can cost the entire direct loop plus discovery. In the new frame-selection workload, exploiting the application’s arithmetic can remove even the one-period walk.

Run `python3 -B independent.py` with Python 3.10+ and the standard library. To include the two original index configurations, append the directory containing the original `experiment.py` as the only argument. All rows compare full final states and byte strings against a direct loop and check retained replies again after subsequent runs.

## Frame selection

An offline image pipeline prepares a one-byte mask per input frame. A phase in `[0, base)` gains `rate` each tick. A carry selects the frame. A lane advances every tick, even when a frame is skipped. Bytes 1 through 254 identify the selected lane, zero skips, and 255 marks a discarded calibration frame. Rates satisfy `1 ≤ rate ≤ base`. At most 254 lanes are available. The ordinary control is `lane*base + phase`. A negative control first counts up to zero, spending one tick per calibration frame.

The result also gives the final control, absolute next frame index, cumulative selections and sum of selected absolute frame indices. A byte count would lose the lane ordering. The demonstration uses eight seeded starts and lengths from 7 to 9,451.

## What was challenged

* **Indexed** uses the original first-visit table with a 64-step budget. **Wide** gives the same algorithm 1,024 steps. Both cap discovery at half the run. A hit uses the saved partial period directly.
* **Anchor** checks only for a return to the starting control, up to 1,024 steps or half the run. It needs no table. After finding period `p`, it walks the first `n % p` steps again to obtain the residual state and byte length. Those calls and writes count.
* **Phase** proposes `base // gcd(rate, base)`. **Joint** takes its least common multiple with the lane count. These are suggestions derived from input configuration. Each is checked before reuse. **Once** uses the joint period with the second check disabled.
* **Events** uses the full application semantics. After calibration, selection number `j` starts at zero-based offset `(j*base - phase - 1) // rate`, for `j ≥ 1`. Fill a zeroed tile of length equal to the smaller of the remaining run and the joint period. Visit just the selected offsets, set lane tags and sum the offsets. Translate the sum for whole repeats and the final partial tile. The final phase and lane follow by modular arithmetic.

## Reusing a checked period

For a known nonnegative run length `n`, `advance(step, state, n, hint)` accepts a pure rule `step(q) → (next_q, d, w, a, piece)`. The state changes from `(q, x, y, z)` to `(next_q, x+d, y+w, z+x*w+a)` and appends the bytes of `piece`. Arithmetic uses exact integers. Control values alone determine the rule. Dependence on identity, changing totals or external effects would invalidate reuse.

For a positive proposed period `p ≤ n//2`, split the first block at `r = n % p`. Save that partial state and output length. Run to the boundary and verify that the control returned to the same plain integer, string or bytes value and exact type. On a mismatch, if at least four blocks fit and the type is unchanged, retain the first block as a prefix and try from its end. The same remainder works again. If both checks fail, continue from the current state and concatenate in order. No action gets repeated on this path. Tiny runs below eight steps and unsuitable hints use the direct loop. Omitting a hint selects Anchor.

For a verified block, let `D, W, S` be the changes in position, weight and score. Let `k` count complete blocks after any prefix. Copy `t`, numbered from zero, adds `S + t*D*W`. From the saved partial state add `k*D` to position, `k*W` to weight and `k*S + D*W*k*(k-1)//2 + k*D*partial_weight_change` to the score. Its control is already correct. Output is the prefix, repeated block and saved partial bytes in that order. These are standard cycle, prefix-sum and arithmetic-progression techniques.

## Work on complete outputs

| Case | Direct | Indexed | Wide | Anchor | Phase | Once | Joint | Event positions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| thin | 9,451 | 9,451 | 251 | 415 | 251 | 251 | 251 | 7 |
| busy | 3,215 | 3,215 | 127 | 167 | 127 | 127 | 127 | 61 |
| lanes | 2,249 | 33 | 33 | 38 | 2,249 | 33 | 33 | 6 |
| cold | 2,057 | 18 | 18 | 2,057 | 34 | 2,057 | 34 | 3 |
| ramp | 2,057 | 57 | 57 | 2,057 | 2,057 | 2,057 | 2,057 | 3 |
| long | 509 | 509 | 509 | 509 | 509 | 509 | 509 | 14 |
| dense | 1,311 | 5 | 5 | 6 | 1,311 | 5 | 5 | 5 |
| tiny | 7 | 7 | 7 | 7 | 7 | 7 | 7 | 1 |

The first seven columns of results count actual transition calls. The last counts selected offsets visited by the specialized planner. An event requires arithmetic and a mask write. It is a different unit of work from a transition.

* **Thin** has seven selections per 251 ticks. Joint and Wide both use 251 calls for 9,451 frames. Joint checks one endpoint. Wide makes 252 lookups and stores 251 keys and snapshots. Anchor checks 251 endpoints and spends 164 additional calls on the tail.
* **Lanes** repeats its phase after 11 ticks but its three lanes need 33. An incomplete hint fails safely. A single calibration frame in **cold** defeats the origin check. The second check cuts 2,057 calls to 34, while the index needs 18.
* **Ramp** spends 40 ticks calibrating before a 17-tick cycle. Both proposed endpoints miss. Wide and Indexed succeed at 57 calls. In **long**, the true period is 1,921 and only 509 ticks are requested. Joint declines. The specialized planner fills the mask with 14 selected offsets.

Across these eight synthetic streams the direct loop makes 20,856 calls. Indexed makes 13,295. **Wide uses the fewest calls among the general methods** with 1,007 against 3,023 for Joint. Wide pays for 752 dictionary lookups, 746 insertions and 745 saved tuples across the runs. Joint makes eight endpoint checks and writes eight remainder snapshots, retaining constant control metadata. It pays for eight greatest-common-divisor calls and eight least-common-multiple calls, even though two streams decline the hint. Each callback-based method builds 38 one-byte tags in total. No cache survives a call.

The Events planner needs the application formula and the same 16 period calculations. It visits 100 selected offsets across the tiles. It still returns all 20,856 bytes. Logical output writes total 41,712 for Direct, 24,598 for Wide, 25,926 for Joint and 24,248 for Events. These include visited appends or tile initialization and selected writes, explicit repeated blocks and final bytes. Allocator moves and verification copies are excluded. Expansion uses at most ten joined parts and space linear in output size. Integer widths and key sizes affect arithmetic and comparison cost.

## Boundaries

The experiment counts calls, probes, stored entries and payload writes. No timing ratio follows. A successful proposal avoids enough work only if the omitted action and append costs exceed period calculation, control checks, summary arithmetic and expansion. Hints outside the useful range still cost whatever the caller paid to obtain them. Prefer a direct loop when controls never repeat or the next action depends on running totals. A larger index budget can capture a periodic tail even when the initial control never recurs.

The standalone checks cover small period boundaries, two fresh random seeds for 200 frame streams and 200 signed rules with variable byte output, changing control types and a silent recurring block. A three-frame regression checks a tile of length two plus one trailing byte. An early expansion shortcut dropped that last byte when exactly one full copy fit. The retained test covers both starting phases.
