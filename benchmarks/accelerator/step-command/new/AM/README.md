# Exhibition tickets paid at entry

An exhibition runs morning, afternoon and evening sessions. Each tick admits one session. Afternoon tickets carry a premium and the evening session offers a discount. The ledger opens with one earlier day of sales. Its first two fields count reservations for the current and following sessions. Its last two count all tickets issued and receipts in cents.

Every reserved visitor arrives and pays the session price alongside walk-ins. The clerk adds the combined attendance and payment to the ledger. New reservations supplement the following session and open bookings for the session after that. The evening session accepts reservations for the next day.

Both opening reservation counts leave the queue within two ticks. Each later session admits at most 95 people at up to 1,850 cents apiece. Cumulative totals and composed offsets therefore grow at most linearly. The model repeats the same daily demand pattern and excludes capacity limits, refunds and missed reservations.
