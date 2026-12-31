# Directional bus capacity on a shared corridor

A planner wants to know how long the buses inside a shared corridor offer more seats in one direction. Each inbound bus adds its seating capacity at entry. Each outbound bus subtracts its capacity. Both contributions end at exit. A zero balance can mean equal capacity or an empty road.

Three lines run in both directions. Their schedules use 90-second signal cycles, with shorter inbound headways during the morning peak and shorter outbound headways during the afternoon peak. Bus sizes vary by line. Delayed arrivals can reverse scheduled entry order. Overnight gaps separate service days.

The generator merges six timetables until it has the requested trip count. It rounds all boundaries onto one reporting clock. Short trips can disappear at coarse resolutions. The dense reference handles small clocks only. The model measures available seating capacity and ignores passenger counts and traffic feedback.
