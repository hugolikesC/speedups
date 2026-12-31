# Ferry terminal crew hours

Each tick covers one day at a terminal staffed around the clock. Four crews rotate through early, late, night and rest in that order. A seeded seven-day timetable starts on Monday. Watch lengths divide the 24 hours, with longer daytime coverage planned for Friday and Saturday.

The first four state entries are crew sizes in duty order. The next four are the same crews' cumulative paid person-hours. Each working crew adds its headcount times its watch length, plus one hour for its lead to brief the next watch. Balances move with the crews when duties rotate. Rest adds no hours.

Headcounts stay fixed. Each crew works at most ten hours per person per day plus one handover, so balances and composed coefficients grow at most linearly. The model assumes no absences or substitutions.

Run `python3 -IBS -bb check.py` to verify daily updates and the full 28-day rotation.
