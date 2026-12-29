# Weekly work order labels

A maintenance planner assigns every work order to a weekly schedule. Each ASCII record contains a local service date and a unique ticket number. The result is one ISO week label per ticket in the original order. For example, `2021-01-01|WO-00000000004237` belongs to `2020-W53`. The next schedule, `2021-W01`, starts on Monday, January 4.

The input uses a ten-byte date in year-month-day order with zero-padded fields. The generator chooses a starting date and cycles through k consecutive days while issuing distinct ticket numbers. Its starting date falls between 2000 and 2099. Even an 8192-day schedule stays within the calendar range. The batch calculation also accepts scattered dates, repeated tickets and records in any order.

## Two opportunities to share work

The ordinary preparation step decodes the date prefix to text. The final step parses the date and formats its ISO year and week number. Several tickets for the same day can share the whole final step.

The handwritten batch version first looks up the ten original date bytes. A hit also saves decoding. On a miss it parses the date and checks a second dictionary indexed by week. Calendar ordinal 1 was a Monday, so subtracting one and dividing by seven with integer division groups each Monday through Sunday together, including weeks that cross January 1. The first observed day in each group supplies the ISO year and week label.

Both dictionaries start empty on every call. Storage beyond the output scales with the distinct dates and weeks present. Even when all dates differ, neighboring dates may share a label. For short lists or dates spread across separate weeks, dictionary lookups and ordinal calculations can add work without saving any formatting.
