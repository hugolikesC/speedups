# Work calendar labels for incoming orders

A workshop groups incoming orders by planning week. An order logged Monday through Friday belongs to that week's queue. Saturday and Sunday arrivals go into the following Monday's queue. Each timestamp already uses the workshop's local calendar. The rule ignores public holidays and makes no time zone conversions.

For example, `2024-12-28T16:45:00` is a Saturday. Its calendar day is ordinal 739248. The label is `2025-W01 (2024-12-30 to 2025-01-03)`. The Monday falls in December, and the ISO week belongs to the next year.

## Two stages

The input is an ASCII timestamp in `YYYY-MM-DDTHH:MM:SS` format. `prepare` reads the date as an integer Gregorian ordinal, a day key that can also support daily totals. `finish` calculates the assigned Monday, finds Friday four days later and prints the ISO week number and both dates.

Ordinal 1 is a Monday. Adding one to an ordinal before dividing by seven with integer division puts Saturday through the following Friday in one group. If that quotient is q, the group's Monday has ordinal `7 * q + 1`.

## Reusing a weekly label

`fast` keeps two dictionaries for the duration of the call. A date prefix already seen gives the complete label without another parse. A new date can still share a planning week with an earlier date. In that case the second dictionary saves the calendar conversion and formatting for both endpoints. The loop appends one label per order in input order.

The dictionaries hold one entry per distinct date and one per distinct planning week. A small batch or a sparse archive with one order per week may pay for both lookups without reusing any work.

## Synthetic inputs

The seed selects a starting day and a time offset. Position i uses the starting day plus `i % k` days. The first k positions therefore cover exactly k dates, and the date cycle is independent of batch length. Times advance by seven seconds per position within a 24-hour clock. Even 8,192 positions span less than one full clock cycle, so timestamps remain distinct when every order falls on the same day.
