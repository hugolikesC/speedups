# Counting carton-nights by delivery group

The warehouse opens Monday with Sunday’s delivery on the dock, Sunday’s picks staged and a shelf reserve. Sunday, Tuesday and Thursday deliveries exactly cover the next two, two and three picking days respectively. By Sunday evening the three balances repeat. Weekly receipts and dispatches each equal the sum of the three deliveries.

Each moving carton spends one night on the dock and one staged. Tuesday, Thursday and Saturday picks spend one extra night on the shelf. Sunday picks spend two. Adding seven nights per reserve carton gives the weekly total. Advance multiplies these increments by completed weeks and replays at most six days, using constant time and space.

Generated loads never exceed 626 cartons. Shelves hold at most one load plus 197 reserve cartons, and staging holds at most 347. Daily increments stay below 1800, so signed 64-bit arithmetic suffices through 10¹⁵ days before conversion to big integers. Other opening balances or delivery patterns invalidate this shortcut.
