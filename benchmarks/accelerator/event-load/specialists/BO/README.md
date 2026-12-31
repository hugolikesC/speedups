# Sorting pump changes one day at a time

Logs of at most 56 records and clocks with fewer ticks than records use a dictionary of changes, sorting only distinct boundary times. Otherwise at least three banks per full day guarantee 16 or more ticks per day. Same-day main starts precede the first bank’s shutdown by at least 510 minutes. The next day’s starts follow it by at least 770 minutes. Rounding preserves both gaps, so this shutdown identifies the daily record count.

The solver sorts endpoint indices within each day and reuses wattage changes until a partial final day. The talk lies inside every main run and misses all jets and transfers. Its duration moves from the combined main load to the exact reduced wattage. Other loads fit ten-watt bins.

With at most eight banks, daily sorting takes linear total work. The method requires fixed bank settings and the seven-record order.
