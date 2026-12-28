# Reconstructing trolley loans from handover scans

A rental counter lends four numbered loading trolleys to customers. Staff
scan the trolley once each time it crosses the counter in either direction.
The scanner records the trolley number alone. The desk needs the set still
on loan at the end of the log.

Bit i of the initial state is one when trolley i is out, for i from 0 to 3.
A scan of i changes its status from available to on loan or back again.
Return one final four-bit integer per counter in input order. For example,
state 2 starts with trolley 1 out. Scans 1, 0, 2, 0, 3 leave trolleys 2
and 3 out, giving state 12.

Each seed generates 48 separate counters with 800 to 1,600 handovers each.
A counter starts in one of 16 possible states. When both directions are
possible, its chance of issuing a trolley ranges from 40 to 60 percent.
The generator chooses uniformly among trolleys eligible for the selected
direction. It records actual transfers only. Logs can end mid-loan.

## Why the starting state persists

Each transition is a permutation. Applying the same scans to two counters
preserves every bit on which their initial states differ. No suffix of the
log can establish a unique final state independently of the starting state.

The specialist reads each toggle mask from the transition out of state
zero. Toggles commute and equal pairs cancel. Three byte counts give the
parities for trolleys 0 through 2. Subtracting those parities from the log
length gives the parity for trolley 3 after reduction modulo two. Apply
the masks with odd counts to the initial state. This takes three linear
scans and constant working storage per counter besides the results.

This rule assumes one scan per completed handover, stable trolley numbers
and no other changes of custody. A missed or duplicated scan can leave a
wrong status indefinitely. Explicit issue and return codes, stocktakes
and requests for intermediate states would require different handling.

Run `python3 -B check.py` with Python 3.10 or newer to compare the answers
with chronological replay, including empty inputs, every initial state
and every scan sequence through length four.
