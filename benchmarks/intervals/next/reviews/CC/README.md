# Checking ordered warehouse balances across edits

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with two trusted, inspected source files. Both modules execute when loaded. The script checks each engine against an independent calculation and exits with an error on the first discrepancy.

Each day has a rule for updating the handling mode and a signed carton change per load. The number of loads depends on the absolute weekday. Repeating a day keeps that weekday fixed while the handling mode advances. A reply includes the final mode, visit count, net change and sum of end-of-day balances starting from zero. Joining a second segment adds the first segment's net change to every balance in the second. Reversing the segments can change the result.

The oracle instead weights each movement by the number of balances that include it. For runs of 2^63 − 1 visits it evaluates 19 steps, verifies that the supplied period returns to the same mode, then sums the weights for each phase as an arithmetic progression. It uses neither engine's scan, join or route discovery.

* The ordinary stream uses 103 days, one mode and width 12. Nine edge alignments share a complete interior. Repeated edits touch both sides of the split at day 48 and the short final block. Whole ranges, empty ranges, single days, repeats, a batch touching every block and a clear check that each answer sees the latest edits.
* The adversarial stream uses 19 modes. Two paths merge into a route or enter a seven-cycle at a different phase. Clearing and changing the first starting mode can move the stored cycle anchor. Runs include lengths 18 and 19 on opposite sides of the route threshold. Duplicate writes switch one day to a 19-cycle while another keeps the earlier rule. Then 551 distinct repeats exceed the 512-entry exact reply cache. The stream restores the earlier rule and checks it again after clearing.

The script checks exact reply types, including `None` for edits and clears. Items and summaries are immutable wrappers that reject hashing and equality comparisons. All query and repeat replies are checked again after releasing the engines. The two streams cover 900 operations per engine. They leave larger transition graphs, auxiliary cache exhaustion and other edit patterns untested. The checks measure no execution costs.
