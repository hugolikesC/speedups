# Garden tool lending pickup options

A community tool library lends each tool for two hours and reserves one more hour for cleaning and inspection. It opens for six hours a day, six days a week. The booking page needs the number of possible pickup times for each tool. A pickup starts on the hour and all three hours must be free on the same day.

Each integer holds a weekly calendar. The low six bits describe the first day, with bit zero representing the first hour. The next six bits describe the second day and so on. A set bit means free. Four consecutive free hours on one day offer two alternative starts. The options can overlap, so the count does not measure how many loans can be accepted together. Two free hours before closing and one the next morning offer no start.

## Calculation

`convert` extracts one day at a time. Intersecting the free bits with copies shifted right by one and two leaves a set bit wherever three consecutive hours are available. Counting these bits for each day and adding gives a result between 0 and 24.

`fast` does the same intersection on the whole week. A fixed mask allows only the first four start positions of each day. Those are exactly the positions whose following two hours belong to that day. One population count then covers all six days.

A single repeated calendar needs just one calculation. Otherwise batches of at least 16 entries get a local dictionary of distinct calendars. When at least a third of the entries repeat, the function fills the dictionary once per distinct value and looks up each request in order. It computes the other batches directly. These cutoffs are heuristics. Finding duplicates costs time and space even on entirely distinct calendars, and a batch just below the size cutoff can miss useful reuse. The packed calculation assumes fixed opening hours and a fixed loan and service duration.

## Inputs and checks

`unique` starts at a seed-dependent offset and advances by an odd stride modulo 2 to the power 36. The stride is coprime to the modulus, so the first 8192 calendars are distinct. These synthetic schedules cover arbitrary availability patterns without modeling demand.

Run `python3 -B -bb check.py` in this directory. The check enumerates three-hour windows in binary strings independently, covers every adjacent pair of day schedules at each boundary, and checks ordered results for empty, distinct, mixed and repeated batches.
