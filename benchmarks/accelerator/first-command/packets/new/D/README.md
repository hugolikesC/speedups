# Planning foot passenger service at a ferry terminal

A duty planner compares terminal demand and travel times across proposed sailings. Each group of four jobs presents the calculations in a fresh shuffled order.

The booking calculation matches parties to departures and totals passenger-minutes waiting at the gate. It accounts for walking time, delays and scheduled opening times. The route calculation totals passenger-minutes aboard a stopping service. One more passenger joins at each successive pier and everyone rides to the terminus.

The boarding calculation advances groups through one to three stations at minute boundaries. It returns the numbers still at each station, completed boardings and cumulative passenger-minutes in transit. The connection calculation follows feeder paths and a ferry loop for requested numbers of hops, returning destinations and elapsed minutes.

These synthetic scenarios assume fixed journey times and sufficient capacity. They omit missed sailings, congestion and weather disruptions.
