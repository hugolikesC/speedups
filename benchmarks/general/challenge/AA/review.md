# Challenge to shared checkpoints for clipped updates

The method transfers to batches of independent counters when a recent run
forces every possible starting value to the same limit. Examples include
bounded stock after replenishment and playback position after repeated seeks.
Only final states may be observable. A shared proof can fail even if many
individual counters clip at different times.

## Competing method

Search backward for a run with a shared direction. If the sum of guaranteed
movements reaches capacity, every request ends that run at the same limit.
For exposure, use the bias or the negated maximum increment. For queues,
service minus the entire arrival count guarantees drain. For panels, the
widest requested panel moves least in either direction. The search can
follow long runs without a fixed horizon.

After a reset, a single remaining monotone run of exposure or panel edits
needs only one final clamp per request. With mixed signs, replay each clamp.
For a long exposure replay with few distinct bias and scale pairs, build
exact 256-entry delta tables inside the call. Require at least three
evaluations per table cell on average, charging palette discovery too.

## What the examples establish

The first three generators guarantee resets. The fade adds at least
16 × 16 against capacity 255, the quiet period drains at least 9 × 3
against 24, and the scroll adds at least 34 × 1 against 32. Both searches
can therefore leave only 24, 36 and 24 individual updates respectively
across twelve requests. These cases establish opportunity for skipping
work, but give little evidence that a more elaborate search is necessary.

The strongest limitation is dependence on a recent **shared** reset.
The alternating exposure bounds straddle zero. Neither search removes
any updates, and the competitor scans the entire history. Its two lookup
tables replace arithmetic while still requiring one lookup and clamp per
update. With many distinct parameter pairs even this option disappears.
The submitted threshold proof also handles interruptions that defeat
the run proof. For capacity 10, alternating increments +6, −1, +6 force
10 despite neither positive run reaching 10 alone.

Run `python3 -B check.py PATH_TO_TRIAL_PY` for complete ordered comparisons
on both seeds and short exhaustive and boundary cases. No timing inference
is made from operation counts.
