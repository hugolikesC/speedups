# Counting isolated windows without sorting their endpoints

Disjoint windows in chronological or reverse order contribute their durations directly. An unexpected overlap or inversion discards the partial tally. Identical windows need only a sum of their loads.

For n events, a span of at most 2n ticks permits a dense difference table, even far from zero. Otherwise the solver sorts by start. A window is isolated if previous windows end by its start and the next starts at or after its end. The solver counts it immediately and sorts endpoints only for the remaining windows.

Between consecutive endpoints the signed load is constant. Equal endpoints contribute no duration. Subtracting all nonzero durations from the horizon recovers both gaps and exact cancellation.

Load lookups take expected constant time. A 512-key cap bounds collision costs. Full tables produce partial totals for a final sorted merge. Many distinct loads therefore require extra sorting. Worst-case time is O(n log(n+1)) with O(n+1) space.
