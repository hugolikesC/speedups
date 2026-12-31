# Weekly attendance for overlapping workshops

A studio offers a workshop in three weekly sessions. A new cohort starts each week, with two group sizes alternating on the calendar. Two earlier cohorts may already be due for their second and third sessions when the report begins.

Each tick records one week. Enrolment counts each participant once, visits count every session attended, and completions count participants at their third session. The report adds all three totals before advancing the cohorts. Changing the intake first would credit the wrong group.

The independent check counts starts in pairs of weeks. Shifting those starts by one and two weeks gives the return visits and completions after accounting for earlier cohorts. Group sizes stay bounded. Each weekly increment has at most three contributions, so composed coefficients grow at most linearly and fit in 52 magnitude bits through a quadrillion weeks.

The projection assumes full attendance, distinct participants and no breaks in the schedule.
