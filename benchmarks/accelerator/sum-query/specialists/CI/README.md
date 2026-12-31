# Dispatch totals by route and cutoff

The fixed query reads bookings, departures and stacks. Booking field 1 must equal departure field 0. Departure field 1 must strictly exceed stack field 0. Each stack holds 24 totes.

For each route, count bookings and sum 24 times rental minus collection. Each departure contributes that many pairs and those receipts less freight per pair. Add both quantities across routes sharing a cutoff.

Sort the distinct cutoffs. From latest to earliest, accumulate pair count P, receipts R and the sum T of cutoff minutes over pairs. A stack released at minute r uses the suffix beginning at the first cutoff strictly greater than r. Its contribution in cents is R minus 24P times the washing price minus (T − rP) times the holding rate. Only these coefficients are shared across equal release times. Each physical stack contributes separately.

For N rows, D matching cutoff times and U distinct release times, expected work is O(N + (D + U) log(D + 1)). Storage is linear in distinct routes and times. Many unique times reduce reuse.
