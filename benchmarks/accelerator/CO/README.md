# Television guide placement review

A guide editor checks the eight card placements likely to receive the
most attention. A listing may appear in a wide channel grid and again
in a narrow local panel. Those placements need separate layout checks.
The result therefore contains **positions in the current request**, even
when several positions refer to the same listing.

## Inputs and ranking

The guide covers 32 channels and eight consecutive half-hours. An item
is eight times the zero-based channel number plus the half-hour number,
so it fits in one byte. Each frame applies all replacements before
evaluating its ordered list of items. The 104 fields are as follows.

| Field | Meaning |
|---|---|
| `base_c` | Usual audience on channel c, from 0 to 50,000 |
| `live_c` | Current audience in the same range, or −1 for a missing report |
| `slots_c` | An eight-bit mask with bit s set if channel c has a listing in slot s |
| `share_s` | Estimated percentage of viewers opening the guide in slot s, from 0 to 100 |

An unlisted slot scores zero. Slot zero uses the live audience, slot one
uses the average of live and usual audiences rounded up, and later slots
use the usual audience. A missing live count falls back to the usual one.
Zero is a valid live count.

Multiply the audience by the percentage and divide by 100, rounding
half up to a whole impression. Round up to thousands and cap the result
at band 12. The highest bands win, with earlier positions first within
a band. For example, 1,001 and 2,000 impressions both give band 2.

## Editing sessions

The ordinary session moves among overlapping current, local and evening
panels. Live reports change more often for the first twelve channels.
Listings, historical estimates and the share for a half-hour change
occasionally. A change to a current count has no effect on later evening
slots.

The adverse session previews successive regional editions with different
audiences, schedules and viewing patterns. Each request combines two
overlapping panels. Most fields change together, leaving little work to
reuse across editions.

## Specialist

A 256-byte table maps each item to its final band or to 255 for an unknown
band. The value 255 is available because only bands 0 through 12 are valid.
The input item 255 still has its own table entry.

A changed live report invalidates the first two cells in its channel row.
A changed usual audience or listing mask invalidates that whole row. A
share change invalidates one column. These regions cover every possible
read, including a later switch from a live report to the fallback. For
32 or more replacements the solver clears the table in one operation.
This conservative choice can discard useful entries.

Byte translation maps a request to its bands. A second translation turns
unknown bands into a selection mask for visiting just the missing entries.
Each demanded cell is filled once until invalidated. With audience times
percentage equal to P, the combined band before capping is
`(P + 99950) // 100000`. The constant includes 50 for the first rounding
and 999 times 100 for the second. Translating again after repairs preserves
every duplicate in position order.

Searching the band bytes from band 12 down to zero gives positions in the
required order without sorting. Each search resumes just after the last
hit in that band. With thirteen bands and eight winners, this takes eight
successful searches and at most twelve searches that exhaust a band.

## Transfer and limits

A runtime could detect small integer domains, cache the output of a pure
calculation and its transform together, and use field dependencies to
invalidate entries. Branch-dependent reads would need fresh dependency
tracking when an entry is rebuilt. Stable selection by band also applies
when the raw values vary widely but the displayed priorities are few.

Run `python3 -B check.py` for full fresh ranking on seeds 1 and 2 and
a hand-checked guide. In the two ordinary sessions the table needs at
most 946 and 676 band evaluations for 5,192 and 5,108 placements. For
the regional editions the bounds rise to 3,208 and 3,272 evaluations for
4,048 and 4,128 placements. These bounds count each initially empty or
invalidated cell as a possible fill, capped by the number of distinct
items requested within each frame summed across the session. They
exclude setup, translations, selection and result construction.
A much larger domain would make a dense table less attractive, and
many distinct bands would require more passes over each request.
