# Pricing early check-in during room turnover

A hotel desk considers promising a standard room before normal check-in. Each booking gets a requested arrival slot and sometimes a second quote thirty minutes later. Earlier slots command higher fees.

Each quote records available service minutes, turnover ID, arrival minute after midnight and fee in cents. The matching ledger row gives the ID, scheduled checkout minute, walking minutes and priority surcharge in cents per active minute. Historical trials record cleaning, inspection, waiting and total elapsed minutes together. Waiting delays release but incurs no surcharge.

A trial qualifies if the room is ready by the promised minute, including an exact tie. For each arrival slot, count successful quote and trial pairs and sum fees minus priority surcharges, including walking. Negative margins remain. For reliability, divide the count by the number of quotes for that slot times the number of trials. All quotes share the same trial pool. Staffing conflicts and late penalties are excluded.
