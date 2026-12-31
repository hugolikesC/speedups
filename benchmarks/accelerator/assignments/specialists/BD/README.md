# Counting departures and dock occupancy together

The first two dispatches remove the original loading and staged batches.
After those departures the dock holds the two alternating supply waves in
the same order as the next two arrivals. Each further pair of departures
ships one of each wave and restores that order. An odd remaining slot ships
the first wave and swaps the order. Zero and one slot have separate cases.

The sum of loading counts over the reporting period equals the number of
cartons shipped during it. Every staged batch becomes the next loading
batch. The sum of staged counts therefore drops the original load from
the departure sum and adds the final load. Adding both sums and multiplying
by 15 gives the additional carton-minutes.

The formula preserves both initial totals and works with signed integer
inputs. It assumes complete transfers every quarter hour and a repeating
pair of arrivals. It uses a constant number of integer operations and
storage slots. Integer sizes grow with the bit length of the horizon.
