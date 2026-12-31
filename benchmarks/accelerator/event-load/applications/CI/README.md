# City park lawn permits

A parks office wants the number of minutes spent at each combined reserved headcount across its lawns. The clock starts Monday at 06:00 and includes idle nights. Each permit adds places from its start minute up to, but excluding, its end minute.

A seeded generator picks a day uniformly and chooses among available start bands. Weekday fitness, school and sports bookings can repeat weekly for up to six meetings. Weekend games, picnics and other gatherings use single dates. Most starts fall on quarter hours. A meeting can have one extra line for cancellation, a smaller group or guests joining fifteen minutes late. The generator clips sessions at the reporting boundary and stops at the requested line count. A zero horizon yields empty intervals.

The model ignores lawn capacity, weather and actual attendance. Generation visits bookings directly. The control accumulates minute differences and counts every minute, so it needs a short horizon.
