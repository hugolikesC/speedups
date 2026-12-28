# Weekly ferry boarding slots

A ferry terminal looks up staffing rules in a recurring schedule with one entry per quarter hour. Each input is a departure forecast in whole Unix seconds from 0 through 10^12. The terminal uses a fixed local offset of five hours and thirty minutes east of UTC. Boarding opens 35 minutes before departure. Each day lasts exactly 86,400 seconds.

The lookup uses the quarter hour containing the opening time. Slot 0 starts at 04:00 local on Monday. Each service day has 96 slots, so the last slot, 671, covers Monday from 03:45 up to 04:00. For example, a Sunday departure at 23:05 UTC opens for boarding at exactly 04:00 local on Monday and maps to slot 0. One second earlier maps to 671.

## Calculation

`convert` finds the local opening time and assigns the hours before 04:00 to the previous service day. It combines the weekday and quarter hour into one index.

`fast` shifts the time origin once per batch. Thursday, the weekday of the Unix epoch, is three days past Monday. Adding those three days and the local offset, then subtracting the boarding lead and service day start, gives a shift of 262,500 seconds. Taking the remainder modulo 604,800 gives the position in the service week. Integer division by 900 selects the slot, including at the weekly boundary.

A uniform batch needs just one calculation. For batches of at least 256 departures, at most 32 distinct timestamps in the first 64 positions trigger a cache local to that call. Other batches use the arithmetic directly in a list comprehension and convert the list to a tuple. All paths preserve order and duplicates.

The sample can miss later repeats or suggest a cache just before a run of unique forecasts. Cache setup and lookups can outweigh this short calculation. The cache can hold one entry per distinct timestamp. The direct batch path uses a temporary list. Zones with changing offsets or exceptional service days would require a different calendar model.

## Synthetic inputs and checks

Each seed chooses an origin and an odd stride through 16,384 hour blocks. An odd stride is coprime to this power of two, so the first 8,192 visits are distinct. The offset within each hour stays below 3,600 seconds. Even at the largest seed, all timestamps are below 2,633,000,000.

The checker uses a separate search over quarter-hour boundaries anchored at the first Monday service opening. It checks both implementations on hand examples, empty and large inputs, permutations, repeated forecasts and mixed batches.
