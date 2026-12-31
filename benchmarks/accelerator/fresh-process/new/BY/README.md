# Tide gauge archive

A fictional gauge records water height in millimetres relative to a local
datum every fifteen minutes. Waves with periods of 745 and 720 minutes
drift in and out of phase. A daily component makes successive peaks
unequal. The seed changes amplitudes, phases, a gradual weather offset and
small reading errors.

Each archive view requests the low, high and total for the preceding six
hours, 25 hours and fortnight. The total supports a mean over available
readings. Sessions start at random times and step back by one, six or
24 hours. Windows stop at the archive boundary.

The smooth arcs omit local shoreline effects, gaps and instrument outages.
