# Choosing hours for private climbing lessons

A climbing gym chooses when to advertise lessons by replaying past bookings against available wall time and instructor quotes. Each synthetic table has n rows.

Each opening records its ID, local start hour, available quarter hours and wall cost per quarter hour. A booking records its duration in quarter hours, party size, admission per guest and number of shoe rentals. Each instructor quote records its ID, opening ID, rate per quarter hour and fixed fee. Prices are in cents.

Lessons start when openings begin. An exact fit qualifies. Quotes apply only to their openings. Charge 400 cents per rental and subtract the fixed fee and both rates for the lesson duration.

The report counts alternatives and sums their margins by starting hour. Repeated bookings preserve demand frequency. Offers compete for the same opening. Divide each total by its count to compare average margins.
