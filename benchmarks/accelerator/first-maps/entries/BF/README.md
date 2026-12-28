# Departure labels for a weekly transit board

Each input is a whole number of seconds since a Monday midnight in a synthetic timetable. Every day has 86400 seconds. The board shows the service weekday and departure time to the minute, dropping leftover seconds. A service day runs from 03:00 through 02:59 the following morning. For example, Tuesday at 01:15 appears as `Mon 25:15`, keeping late departures with Monday's schedule. The labels contain no calendar dates or time zone adjustments.

The sample timetable combines two lines that each run every 900 seconds. The second line departs 300 to 600 seconds after the first in each interval, so every stamp is distinct. An odd multiplier modulo a power of two gives each permitted seed a distinct starting offset. Even the last of 8192 departures stays below 1.08 billion seconds.

## Formatting a batch

The single conversion splits the timestamp into calendar days, hours and remaining seconds, then adjusts early departures. The batch version uses the number of whole hours since Monday at 03:00. Its remainder modulo 168 selects a service hour in a seven-day week, including the previous Sunday for early Monday departures. The minute within that hour is unchanged by the shift.

Once there are 24 values to format, the function builds the 60 digit pairs and 24 hour fragments once for that call. With at least 168 values it also joins weekdays and hours into complete prefixes. Each departure then needs only its prefix and minute. Smaller jobs use the single conversion directly.

A constant batch needs just one label. For other batches, frequent repeats in a short prefix trigger exact deduplication and a final lookup for every position. This decision affects cost only. A repetitive prefix can hide a long distinct tail, or miss repeats concentrated at the end. The dictionary, gather and temporary strings can outweigh the formatting work near the cutoffs. No table survives a call.
