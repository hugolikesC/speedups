# Advancing an office mail ledger by complete weeks

The six counters track waiting letters, letter pages, registered packets, packet contents, dispatched pieces and dispatched pages. The schedule starts on Monday and repeats every five business days. Each morning the clerk sends all letters. On Tuesdays and Fridays the courier also takes every waiting packet. Sorting follows dispatch.

Count one future routing sheet with each incoming packet. Across any number of complete weeks, dispatched volume equals opening stock plus arrivals minus closing stock. Friday clears both trays before sorting, so closing stock consists exactly of that Friday’s arrivals. Multiplying weekly arrivals by the number of weeks and adjusting for the two stock levels updates both totals. The remaining zero to four days follow the morning rules directly.

Time and storage are constant for this fixed schedule. Daily arrivals including routing sheets contribute at most 210 pages. Even with opening stock and prior totals, 10¹⁵ days fit in signed 64 bits. Larger volumes or different pickup rules require a new analysis.
