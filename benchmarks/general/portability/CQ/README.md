# Parcel delivery previews

A shipping form refreshes the freight charge, optional fees and expected
arrival whenever the sender edits a draft. All rates are fictional.
`cases(seed)` returns two streams in order, `ordinary` and `adverse`.
Each job is `(rows, ())` with 128–768 complete snapshots in a tuple.

| Index | Field and valid integer range |
|---|---|
| 0 | Service, 0 locker, 1 ground to door, 2 express to door |
| 1 | Delivery zone, 0 local, 1 regional, 2 distant |
| 2 | Mass in grams, 1–30,000 |
| 3–5 | Side lengths in whole cm, longest first, each 1–100 |
| 6–7 | Ready weekday, Monday 0 through Sunday 6, and minute of day 0–1,439 |
| 8–9 | Signature and extra coverage switches, each 0 or 1 |
| 10 | Declared value in cents, 1–1,000,000 |

`compute(row)` returns `(freight_cents, extra_cents, calendar_days)`.
A locker quote is unavailable, `(-1, -1, -1)`, above 10,000 g or if any
side exceeds its corresponding 60 × 40 × 30 cm limit. A parcel up to
2,000 g and 40 × 30 × 10 cm costs 350 cents. Other eligible parcels cost
500. Add 75 cents per zone step.

Door delivery bills the greater of mass divided by 500 and volume in
cubic cm divided by 2,500, rounded up to whole units. Ground costs
400 cents plus 95 per zone step and 40 per unit. Express costs 800 plus
160 per zone step and 75 per unit. A requested signature adds 150 for
door delivery only. Coverage adds 1% of declared value, rounded up to
cents with a 50-cent minimum, for any available service.

Dispatch is on the ready day if it is a weekday before 13:00 for express
or 16:00 for other services. Weekend and late parcels leave the next weekday. Count
transit from the day after dispatch, skipping weekends. Locker and ground
take two weekdays plus the zone. Express takes one weekday, or two for
zone 2. There are no holidays. The result counts calendar days from the
ready day, including any wait for dispatch.

For example, `(1, 1, 1200, 30, 20, 10, 4, 960, 1, 1, 7500)` gives
`(615, 225, 6)`. The parcel misses Friday's cutoff, leaves Monday and
arrives Thursday. Switching to a locker gives `(425, 75, 6)`.

## Inputs and checks

The ordinary stream starts 36 ground drafts. Each has four to eight
edits to service, options, ready date or time, or packed weight. The
form remembers the signature switch while a locker is selected. The
adverse stream has as many rows as the ordinary stream, with a new
parcel on each row. A local seeded generator supplies all variations.

`special(rows, ())` returns a tuple of all previews in order. It remembers
the last parcel's mass and dimensions, locker price band and billable
units within one call. It recomputes these when the measurements change.
Both approaches visit every row. The hand implementation retains one
parcel and builds the output in a list before converting it to a tuple.

Run `python3 -B check.py` here with Python 3.10 or later. It compares
both methods with a separate pricing calculation and a day-by-day
calendar, including cutoff, size, rounding and fee boundaries.
