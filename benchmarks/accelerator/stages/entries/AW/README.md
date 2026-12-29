# Twice-monthly work order reviews

A workshop keeps a daily register of incoming orders. Its review calendar covers two batches each month, the 1st through the 15th and the 16th through the last day. Each review takes place on the first weekday after its batch closes. The calendar skips Saturdays and Sundays and ignores holidays.

For example, the timestamp `20240216000000` gives the register key `20240216` and the label `2024-02-16 to 2024-02-29, review Fri 2024-03-01`. An order one second earlier belongs to the first batch and has its review on February 16.

## Values and assumptions

The input is a valid local calendar timestamp written as a decimal integer in YYYYMMDDhhmmss order. Years run from 1900 through 9998, leaving room for a January review in the following year. The clock uses 24-hour time with seconds from 00 through 59. No time zone conversion is needed.

The generator selects a starting date from 2000 through 2039 and an initial time of day from the seed. It cycles through k consecutive dates, so position i uses date i modulo k within this sequence. The time of day advances by 37 seconds per position, wrapping at midnight. Since 37 and 86,400 are coprime, the clock readings stay distinct throughout any allowed batch, even with just one date.

## Sharing the calendar calculation

The ordinary pipeline drops the six clock digits and formats the remaining digits as a daily register key. The second stage uses the month and day to find the next batch boundary, backs up one day for the inclusive closing date and moves a weekend review to Monday. Reusing a daily key saves repeats of the date calculations and label formatting.

The handwritten version groups orders by review period directly. Adding 34 to the day places days 1 through 15 in the range 35 through 49 and days 16 through 31 in the range 50 through 65. The six clock digits cannot push a shifted day across the boundary at 50. Adding 34 million to the timestamp and dividing by 50 million with integer division therefore gives twice the YYYYMM number plus 0 for the first batch or 1 for the second. Dividing this key by 2 recovers the year and month in the quotient and the batch in the remainder.

A local dictionary holds one label per period. Even different register dates can share a label. Lookup follows the original input order and works for any mixture of valid timestamps. A batch spanning many periods may save few calendar calculations while paying for a dictionary entry per period. All labels and lookups are built during the call.
