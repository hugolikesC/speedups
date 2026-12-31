# Visitor places on guided museum tours

A museum plans the number of visitor places it can offer across a sequence of departures. The index x counts departures from zero. The result counts people, assuming each group fills its allocation.

Two slots are reserved for private charters on a separate route. A run of small tours visits a narrow gallery, including both endpoint slots. Other tours can take additional visitors while a coach is parked outside. Only departures strictly between the coach's arrival and departure qualify. Charters take priority over both windows.

Each quadratic encodes two schedule positions as its roots. Coincident charter positions on a short schedule represent a single group. The checks recover the roots and count each category using interval lengths and overlaps.

The synthetic schedule ignores cancellations and staffing limits. Very large departure counts exercise arithmetic and do not represent a practical timetable.
