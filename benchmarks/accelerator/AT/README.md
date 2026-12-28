# Start slots for a weekly television guide

A schedule editor places each programme in the five-minute slot containing its start. The broadcast week begins at 05:00 on Monday. The editor redraws the full guide after a change, including all later programmes moved by a single change in duration.

Each frame supplies local start stamps in listing order. A stamp is the integer form of `YYYYMMDDhhmmss`, with a valid Gregorian date in years 1–9999 and a normal 24-hour clock. Leading zeros may disappear in the integer. This is a civil scheduling grid with exactly 24 hours per day. It does not resolve time zones, daylight saving transitions or leap seconds.

`score` converts a stamp to elapsed civil seconds since the beginning of year 1. That day was a Monday in the proleptic Gregorian calendar. `post` subtracts five hours, rounds down to whole five-minute slots and takes the remainder modulo 2,016. The result is a tuple of slot numbers per frame in the original order, including duplicates. On Monday, 04:59:59 maps to 2,015, 05:00:00 to 0 and 05:05:00 to 1. All timing information comes from the stamps. There are no separate configuration fields.

## Synthetic schedules

The ordinary stream has 22–28 previews. Three services each have 32–40 programme starts and a second airing one hour later. After the first preview, a single duration changes by 15–90 seconds. All subsequent starts on both airings move. Many exact stamps recur, and a moved start can stay within its earlier slot.

The adverse stream covers 12–16 successive weeks of hourly bulletins. Each week has one draft and one revision. The draft varies each bulletin's start by up to four minutes around the hour. A feed correction moves the whole week by 30–180 seconds. All 168 timestamps change together. Across the stream every raw stamp is distinct, even though the same display rule keeps applying.

## Sharing the composed calculation

The specialist separates the calendar date from the decimal clock. A date selects one of seven weekday layouts. Within a day, divide the decimal clock by 500 and round down. The index equals 20 times the hour plus the minute divided by five and rounded down. The leftover four minutes and 59 seconds contribute at most 459 in decimal clock notation, so they cannot change that index.

Each hour therefore needs 12 usable entries at a stride of 20. Eight unused entries correspond to invalid minutes. The layout places each hour at 12 times its distance in hours from Monday 05:00, wrapping modulo 168 hours. Adding the minute bucket gives the same slot as the two-stage computation, including before the Monday boundary.

All tables are built on demand within a call. Subtracting the most recent decimal midnight gives a value from 0 through 235959 for another stamp on that date. Different date prefixes are at least one million apart, so the range check also works for dates arriving out of order. A change of date looks up or computes its weekday layout.

For M items and D distinct dates, the method performs M slot lookups and D calendar conversions. It stores D date references and at most 3,360 layout entries in addition to the output. Short jobs or frequent date changes may leave little reuse.

A general runtime could support a declared partition of a composed calculation into a class and a bounded index. Here those are weekday and clock bucket. The runtime can share a table across different dates once it knows the final answer is constant within each class and bucket. This requires a rule valid across the input domain. Repeated outputs alone cannot establish it, and any caller observing the exact second count would still need that calculation.

Run `python3 -B check.py` to compare all frames with fresh calculations, verify input and result bounds, and exercise both ends of every slot, leap days, date limits, repeats and reverse order.
