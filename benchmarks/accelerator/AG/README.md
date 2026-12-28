# Rental car turnaround dispatch

A dispatcher has twelve places on a board for cars at risk of missing pickup. Each refresh asks which cars would be most urgent if sent through preparation next. The estimates are independent. Selecting a car for display does not reserve a bay or change another car's estimate. Two cars can have identical requirements and deadlines, so each position in the current queue is a separate candidate.

## Inputs and policy

One job covers a day at 1 to 21 depots numbered consecutively from zero. Each depot has six integer fields with its number appended after an underscore, as in `clean_0`. The first five give the next available minute after midnight, from 0 through 1439. An automatic wash can also have value -1 for closed. Travel takes 0 through 60 minutes. A frame replaces the listed estimates before scoring its queue. Times extend linearly past midnight when finishing a late job.

An item encodes `(12 * depot + plan) * 288 + slot`. The pickup minute is five times the slot, numbered 0 through 287. Plans 0 through 11 have the following interpretation.

1. Start at `clean`. The low bit selects a 14 minute deep clean when set and a 6 minute quick clean otherwise.
2. The next bit requests a wash. Use `wash` for 5 minutes if open. During closure use `hand` for 12 minutes.
3. The integer quotient of the plan by four selects no extra work, 4 minutes at `pump`, or 18 minutes at `plug`, respectively.
4. Add the `drive` duration to reach the handoff point.

Each requested resource starts at the later of the car's arrival and the resource's availability. The raw score is projected arrival at handoff minus pickup time in minutes. Add a ten minute handoff margin, round up to five minute units and clamp to 0 through 14. For example, arriving exactly on time gives band 2 and arriving ten minutes early gives band 0. Return twelve zero-based queue positions in descending band order, breaking ties by earlier position.

## Two ways the board changes

The ordinary stream follows one shuttle rush over 32 refreshes. About three in five new requests come from twenty common combinations at two neighboring depots. Other cars bring varied service plans and pickup times. Cars leave throughout the queue, arrivals join the end and some refreshes only update estimates. A wash closure makes the manual queue relevant until reopening.

The adverse stream covers 28 separate arrival waves spaced ten minutes apart. It refreshes every depot and replaces the queue each wave. A common wash package persists but pickup slots advance and most requests come from a broad mix. For seed 1 the ordinary queue has 220 distinct codes among 5,628 positions. The adverse queue has 2,844 among 5,252. Grouping by depot and plan leaves 67 and 72 distinct profiles respectively. These are input counts for that seed.

## Sharing work across deadlines

The specialist builds its tables within each job. It marks all depots dirty initially and subsequently marks a depot when any of its six values changes. For each dirty depot it computes the four finishes after interior cleaning and optional washing, then the three energy alternatives for each finish. Travel completes the projected arrival minute F for each profile.

For pickup slot s the band before clipping is exactly

    floor((F + 14 - 5*s) / 5) = floor((F + 14) / 5) - s

The added 14 includes four minutes for rounding up. Call the integer on the right before subtracting s the intercept. A common byte string has 288 copies of 14, the values 13 down through 1, then 288 zeros. At byte j its value is 301 minus j clipped to the band range. Taking 288 bytes starting at 301 minus the intercept gives every slot for that profile. A negative start can safely be pinned to zero because even slot 287 then has maximum urgency. Nonnegative resource times keep the start at most 301.

The table stores one such slice per profile. A changed estimate only rewrites slices whose start moved. This also handles a change to a closed wash or an unused queue without needing a separate dependency graph. If all slices stay fixed and the full queue tuple is equal, the previous winners remain valid. Otherwise a gather by item code produces one byte per position. Searching that line from highest band to lowest and left to right within a band preserves duplicate positions and the tie rule. Search stops at the twelfth match.

## Transfer and limits

A runtime could split a pure calculation at a shared arrival estimate and cache that estimate by service profile and current dependencies. When the deadline grid and rounding width agree, it can use the integer identity above and track the clipped slice start as the observable change. Delivery windows and machine job deadlines can have this form. If the deadline changes resource selection, this split needs a new proof. A different grid can require keeping the rounding remainder.

The table costs 3,456 bytes per depot for bands alone. Every changed depot revisits all twelve profiles, including unused ones. Gathering builds a temporary tuple of grades and a byte string. Ranking may scan the line for up to fifteen bands. Sparse visits to many depots, short jobs or a wider range of grades can favor direct evaluation or a sparse cache. No previous job contributes to setup.

Run `python3 -B check.py` to validate both streams for seeds 1 and 2 against fresh per-position scoring and sorting. The checks also cover hand-calculated openings and closures, ties at the cutoff, repeated tickets at distinct positions, a 21-depot boundary example and replay after intervening jobs.
