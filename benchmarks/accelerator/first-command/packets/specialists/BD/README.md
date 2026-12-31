# One batch of museum staffing reports

The solver uses the four fixed report definitions and preserves their input order. For each of at most six program codes it totals staff and staff-weighted preparation and handover minutes. Each demonstration then needs two lookups, with repeat counts applied to both terms.

With n galleries there are n(n+1)/2 contiguous tours. Summing over tour lengths gives n(n+1)(n−1)/6 transfers. Each tour also needs one more briefing than transfers and one preparation.

Post assignments rotate, and the accumulated balance has no effect on them. With two to four posts, one schedule restores the teams or shifts them by a half-turn or a coprime offset. At most sixteen intervals determine a complete period and the required remainder. Each interval uses the teams before rotation.

All relief routes reach the same circuit after one departure. A single prefix table then handles full laps and partial trips. Zero departures preserve the starting station.
