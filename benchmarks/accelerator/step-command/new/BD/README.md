# Freight terminal door availability

A terminal has twenty doors. Each tick covers one appointment window of
10 to 30 minutes. A departing truck leaves its door unavailable for the
next window while staff reset the bay. Doors held at the start of a window
return to service at its end.

The first two fields count occupied doors and doors held for reset. The
remaining fields accumulate available door-minutes, occupied door-minutes
and departures. Each window charges the opening counts before applying the
net change in bookings and reserving the newly vacated doors.

The seed selects a repeating booking profile, turnover and window lengths.
Net changes sum to zero over a period. The first window replaces the
initial reset count. Subsequent periods add fixed totals, so the state and
composed coefficients grow at most linearly. The forecast assumes punctual
trucks, interchangeable doors and enough staff to complete every reset.
