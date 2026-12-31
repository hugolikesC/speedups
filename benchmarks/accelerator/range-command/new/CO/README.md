# Placing a training day in a roster

A planner compares roster cycles of one through n workdays. Each plan includes a full cycle and any shorter prefix of the next cycle. A training day can occupy any listed workday. Each placement costs fixed cover points plus a weight in points per squared workday away from the first handover. The report sums scores across alternatives. It assumes interchangeable workdays and ignores individual availability.

Let h be the last day of the full cycle, counting from zero. Across all prefixes, each day r workdays before handover occurs h + 1 times. Each day r workdays after occurs h + 1 − r times. For r from 1 through h, multiply these frequencies by r² and sum. This gives h(h + 1)²(5h + 4)/12.

Summing over h gives n²(n + 1)(n² − 1)/12 squared workdays across n²(n + 1)/2 placements. Both totals follow by successive differences. The specialist uses a fixed number of integer operations.
