# Rack temperatures

A synthetic cooling dashboard monitors twelve equipment racks. Each has
one inlet and six outlets. Each position has a primary probe and a spare.
A scan replaces all 168 readings, including the spares, even when a
particular value happens to repeat. The model combines a common cooling
cycle, changing rack loads, probe noise, a load surge and temporary outages.

`workload.cases(seed)["rack-temperatures"]` returns the initial tuple,
question count, pure callback and 120 pages of edits and requests. Every
active page asks for twelve exception counts, twelve peaks, a heat map of
72 outlet states and three rotating detail panels. Those panels repeat
some summary questions. Two scans have no requests. The same updates
still apply.

## Question and input layout

Readings are integers in hundredths of a degree Celsius from −5,000 to
10,000, or `None` for missing data. Slots 0–83 hold primary readings.
Slots 84–167 hold spares in the same order. The first twelve positions of
each group are the inlets, then six outlets per rack in rack order.

| Question IDs | Answer |
| --- | --- |
| 0–83 | Selected reading, using the spare only if the primary is absent |
| 84–155 | Outlet minus inlet, or `None` if either is missing |
| 156–227 | Outlet state |
| 228–239 | Maximum available outlet per rack, or `None` if all six are missing |
| 240–251 | Number of outlets per rack whose state differs from `ok` |

A missing outlet gives `missing`. An outlet at or above 40 °C gives
`hot` even when the inlet is unavailable. Only other readings require a
rise check. An absent reference gives `no-inlet`, a rise of at least
13 °C gives `high-rise`, and the remaining state is `ok`. These thresholds
are illustrative display settings. The simulated loads often cross the
rise threshold, so the frequency of flags is specific to this test.

An exception count can reach a state, then a rise, then a selected
reading. Each inlet can be shared by six rises. The peak and state checks
also share the outlet readings. A missing primary switches to a spare
whose previous updates may have been irrelevant.

## Direct control

`workload.special(initial, count, compute)` uses this fixed schema directly.
It updates an input dictionary whose integer keys already exist in slot
order. Replacing values preserves that order. On demand it resolves the
probes once, repeats each inlet reference across its six outlets with
`itemgetter`, and computes the whole rack display. Complete scans use
`map` with integer subtraction. Gaps take a separate path.

A flat answer list covers all 252 questions, including intermediate ones.
Gathering by the supplied request IDs preserves duplicates and order.
An edit discards the list. Empty pages defer rebuilding it, and unchanged
inputs can serve another page from the current list. This strategy spends
work on unrequested fields for sparse pages but keeps no dependency graph
or history of old snapshots.

## Verification

Run `python3 -B -bb check.py` with standard-library Python 3.10 or later.
The check compares exact typed replies with a recursive memo cleared for
each page. It separately requests every question in reverse order, checks
the physical relationships and exercises partial updates, unavailable
references, signed readings and equality at both thresholds.

| Seed | Changed readings out of 20,160 | Requests | Distinct frame and question pairs | Max depth |
| --- | ---: | ---: | ---: | ---: |
| 1 | 19,772 | 16,638 | 29,628 | 4 |
| 2 | 19,738 | 16,638 | 29,582 | 4 |

The pair counts cover the generated requests only. The ceiling is
118 active pages × 252 questions, or 29,736 pairs. These are workload
counts and do not establish a runtime advantage.
