# Hourly crane hire charges

A contractor wants the number of hours spent at each combined crane rental rate across its sites. Hour zero is Monday at 6 am. Each entry adds a signed dollar rate from its start up to, but excluding, its end. Idle hours count at zero.

A seeded generator places projects lasting one to ten weekdays on the calendar. The main crane stays on hire between shifts, including weekends. Smaller mobile cranes work four to ten hours. Rates include a shared site adjustment. Eligible bookings have a one-in-eight chance of a credit for their last one to three hours. Entries follow project order and stop at the requested count. Short calendars clip bookings.

The model uses invented prices and assumes independent sites with no fleet limit. Generation takes linear work in the entry count even on very long calendars. The direct calculation needs one difference slot per hour plus an end marker, so use it only for short calendars.
