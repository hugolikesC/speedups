# Reverse event order and increasing load order

Every batch lists intervals in descending order by start, end and signed weight. Each interval includes its start and excludes its end. The first two schedules mirror each other in time. Their load durations agree even though the levels occur in opposite orders.

Common starts test partial cancellation. Common ends test duplicate events. At a handoff, simultaneous departures and arrivals leave the load at negative two throughout. Empty intervals contribute nothing. The long cases include a two-tick cancellation and a final tick above one million.

In the staircase, 22 identical negative loads enter at each square from one through 10,000. Consecutive squares differ by twice the smaller root plus one. The last level persists to the horizon.

The checker independently sums events covering each span between distinct boundaries. It also verifies two short histories tick by tick.
