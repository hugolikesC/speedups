# Comparing rain gauges across rainfall bands

Two gauges record tips every 15 minutes. Each tip represents 0.2 mm.
Rows give reference tips and the nearby gauge's excess tips, which can
be negative. Queries count intervals in a time window and reference
band and sum the signed difference. Both upper bounds are exclusive.

Dry spells alternate with storms lasting one to twelve hours. Depth
varies around eight intensity levels. Relative capture varies by storm
and both gauges carry partial tips forward.

Windows range from empty to archive length. Filters mix preset bands
with adjustable bounds that can cross. The model omits seasonal trends
and missing readings.
