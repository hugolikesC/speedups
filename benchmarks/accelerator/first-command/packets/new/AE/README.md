# Ice rink reservation desk

A rink operator batches four calculations across booking periods. Each group of four jobs uses a fresh ordering, so any eight consecutive jobs include every operation.

The invoice total matches group bookings to tariffs and combines admission, skate rental and concession discounts in cents. For private lessons the desk lists every contiguous booking within a free window of fifteen-minute blocks. Each includes an initial stretch with a coach. Summing the offers supplies the numerator for an average quote.

A rotating schedule tracks advance reservations, admissions and unused places. After check-in, remaining reservations move forward one session and new bookings enter. Capacity covers even the largest modeled turnout.

A rebooking query follows successive alternatives. Each move charges the fare difference plus a fee in cents. Extra sessions lead into a regular rotation. Long chains model repeated changes without checking availability. All prices and counts are synthetic.
