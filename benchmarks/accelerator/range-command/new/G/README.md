# Comparing depot tariffs across dispatch plans

A depot reserves zero through n − 1 rolling cages. Each cage has room for one rigid case and two mailbags. A booking may leave space empty. Any number of the loaded pieces can receive rush service. The tariff changes the standing fee, cage rental, handling charges and rush surcharge by signed amounts in cents.

The result sums the bill change over all count combinations. Each combination counts once regardless of which pieces receive priority. This gives a tariff test total without assuming a traffic forecast.

With c cages, each load of x cases and y bags admits x + y + 1 priority counts. These average half the load. Weighting the case and bag counts by that multiplicity requires only first and second moments of each range. Summing over cages uses powers through degree four.

Run `python3 -IBS -bb check.py` for small comparisons and independent polynomial checks at n = 10¹².
