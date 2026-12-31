# Spare rendering slots by duration

Leases add slots and preview requests subtract them. Each event changes the balance at its start and reverses that change at its end. Combining coincident changes lets the sweep credit each preceding span once. Rounding endpoints down preserves the order of disjoint intervals.

Launches start at least 12 seconds apart. Jobs finish within 21.2 seconds of launch, so at most two launches contribute demand. Each has up to 133 jobs requesting at most four slots each. At most three primary leases of 16 slots and two secondary leases of 12 can overlap. A reversed array covers balances from −1,064 through 72. Short sweeps and unexpected balances use a dictionary instead.

The solver indexes changes directly when the horizon fits within both 4,096 ticks and the event count. Otherwise it sorts distinct endpoints. Expected time is O(n log(n + 1)) with ordinary hashing and space is O(n + 1). Every call builds fresh state.
