# A single large charge after filtering

The synthetic tables model quantities, conversion factors and prices in integer units. Six queries select exactly one combination of physical rows. In the freight example only one of 65,536 pairs qualifies. Treating a strict cutoff as inclusive would admit thousands of duplicates. Repeating that query with no tariffs checks the empty sum.

The credit and cutting examples reach opposite signed 64-bit endpoints through an intermediate charge of 2⁶³. The debit falls one unit below the minimum. Repricing subtracts nearly equal products because two price factors differ by one after multiplication. The factory order needs seven factors to reach 10⁴².

In the ledger, one bulk reversal cancels 100 identical postings and leaves seven units. Both a running total and a single contribution can exceed the signed range. The checker walks the parsed arithmetic for each matching tuple using exact Python integers.
