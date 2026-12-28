# Shortlisting rehearsal bookings with tied scores

A theatre desk reviews offers in submission order. It wants the eight best alternatives for a rehearsal, with enough spare time for late finishes. Two offers can request the same session in the same room and still occupy separate rows. The desk makes a final booking later. These eight alternatives need not be mutually compatible.

## Calendar and ranking

A week has seven days starting on Monday, three periods per day and four rooms per period in main, loft, studio and hall order. The window number is `12 * day + 4 * period + room`. An offer is an integer from 0 to 335 computed as `4 * window + session`. All indices start at zero. Sessions in order are blocking, scene rehearsal, technical cues and dress rehearsal.

Each frame applies absolute replacements to a calendar with 99 fields, then ranks the current tuple of offers. All fields have integer values.

* `open_0` through `open_83` give available minutes from 0 to 1440. Zero closes the window.
* `prep_main`, `prep_loft`, `prep_studio` and `prep_hall` give room changeover minutes from 0 to 1440.
* `blocking`, `scene`, `cues` and `dress` give required minutes from 1 to 1440.
* `crew_mon` through `crew_sun` are daily technical crew flags. Cues and dress require a value of 1. A value of 0 means unavailable.

A closed window or missing required crew gives a score of −1. Otherwise subtract changeover and session length from available minutes. The desk gives band 0 to negative scores, 1 to 0–14 spare minutes, 2 to 15–29 and 3 to 30 or more. For example, 100 minutes of availability with 10 minutes of preparation and 60 minutes of blocking earns the same band as an otherwise identical 120-minute window. The earlier offer wins the tie.

Return eight zero-based positions ordered by decreasing band and then increasing position. If necessary the desk fills the list with band 0 rows for renegotiation.

## Specialist

Each call builds a current calendar and an empty table of 336 cached bands. A changed opening invalidates four cells. A crew flag invalidates the 24 technical offers for its day. A room or session change invalidates 84 cells using the regular spacing of their codes. An equal replacement leaves the table alone. These sets cover every possible read, including reads skipped when a window is closed. They may clear extra cells. A miss evaluates just that offer against the updated calendar.

Scan positions from left to right. Keep only the first eight positions per band. A ninth position already has eight better or equally ranked earlier rows in its own band. As soon as band 3 contains eight entries, return them. No later entry can beat the maximum or precede any of those ties. Otherwise concatenate buckets from highest to lowest until eight positions are filled. This preserves duplicate offers and works even if every row ties.

## Transfer and limits

A general runtime can stop at the eighth maximum using a trusted upper bound on the **postprocessed** value and a tie rule favoring earlier positions. A maximum observed on earlier frames cannot establish this bound. With exact read tracking, a further option is to save the prefix through the eighth maximum and its dependencies. If that prefix and every value it read are unchanged, the same positions win regardless of suffix edits. This extra reuse would require checking prefix equality and tracking reads from losing positions too. The specialist here rescans the needed prefix. It applies invalidations even for skipped suffixes because a later frame may expose those rows.

The ordinary desk has a rolling queue, small calendar edits and occasional unchanged polls. The adverse festival desk switches companies, replaces one day's allocations and revises a session length between polls. Shorter openings and longer rehearsals make the top band scarce. Scanning can then visit every position, and invalidating many cells may cost more than recomputing a small queue. A dense table also depends on a small offer domain.

## Checks

Run `python3 -B check.py`. The check independently calculates spare minutes and bands, fully sorts each frame and compares every returned position. Hand examples cover boundary ties, duplicate rows and a changed window hidden behind an early stop.

Across 32 ordinary frames for each visible seed, the eighth maximum ended the scan after a total of 653 of 5,622 positions for seed 1 and 426 of 5,664 for seed 2. The shortlist changed on 16 and 12 of the 31 transitions respectively. Neither festival stream filled eight places at the maximum in any frame. All 5,545 and 5,570 positions respectively were needed by this scan. These are position counts derived from the full ranking. They exclude calendar updates, cache work and bucket operations and imply no timing result.
