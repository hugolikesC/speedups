# Comparing two tour bus timetables

A tour operator wants to know how a timetable revision changes vehicle time. Each numbered block represents a scheduled leg, a hotel pickup or a turnaround. Its cost is the revised duration minus the published duration in seconds. A request returns the next block to operate and the cumulative change after a specified number of blocks. Negative totals mean time saved.

Each district has a repeating sequence of sightseeing departures. Trips follow the same streets, with adjustments for individual departures. Morning pickup routes merge on a common approach to the hub before joining the rotation. Most requests start at a departure or hotel pickup. Others begin partway through service.

The comparison keeps each bus on a fixed route. It ignores missed connections, dispatch decisions and random traffic. Long requests repeat the timetable and illustrate cumulative changes without predicting actual arrival times.
