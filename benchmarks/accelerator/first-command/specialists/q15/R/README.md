# Freight accounts by departure

Every opening booking leaves on Monday, Wednesday or Friday. Its contribution to storage is respectively zero, two or four weekday nights. For new bookings the solver subtracts Wednesday and Friday departures from cumulative intake to recover each overnight balance. Rush pallets ship immediately.

By Sunday the far queue consists of far bookings since Friday. The middle queue includes far bookings from Wednesday and Thursday plus middle bookings since Friday. Subtracting both from total stock gives the near queue. Every complete week ends with these same balances.

The solver adds the initial queues to the repeated Sunday balances and prices all departures and nights by category. It handles at most six remaining days in order. This requires the repeating Monday start, dispatch before intake, fixed departure days and separate weekday and weekend storage rates. Results retain pallet counts, pallet nights and integer cents.
