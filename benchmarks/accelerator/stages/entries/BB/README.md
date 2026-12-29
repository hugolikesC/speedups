# Work calendar week labels

A maintenance calendar groups scheduled work orders by ISO week. Each record is printable ASCII bytes in the form `YYYY-MM-DDTHH:MM|WO-number`. The date and time are local to the calendar. Each order retains its own position in the result, even if several orders share a day.

For example, `2021-01-01T08:30|WO-1042` yields the date `2021-01-01` and the label `2020-W53`. That Friday belongs to the week that began on Monday, December 28. An ISO week belongs to the year of its Thursday.

## Two stages

The first stage takes the ten date bytes. The second parses the date, obtains its ISO year and week number, and formats an eight-byte label. Reusing that second stage for an equal date can avoid both parsing and formatting. Order numbers and times have no effect on the label.

The generator chooses a start date from the seed. The order at zero-based position i is scheduled `i % k` days later. Consecutive dates have distinct ten-byte representations. With at least k orders, every one of the k dates occurs. Order numbers start at 10,000 times the seed and increase by one, so even the largest batch of 8,192 orders has distinct records.

## Sharing a week across different dates

The handwritten batch function builds a table for each calendar year and month it encounters. On a miss it asks the date library for the ISO weekday as well as the label. Counting back to Monday identifies seven adjacent cells to fill with that label. This works even when the first order encountered for a week falls on Sunday.

Each table holds 31 day positions with six spare cells at either end. A week crossing a month boundary can fill those spare cells without overwriting another month. Only real dates are queried. The other portion of a split week is calculated separately if needed. The implementation assumes valid, zero-padded Gregorian dates and makes no assumption about input order.

The batch function parses one date per distinct combination of calendar month and ISO week. It still looks up a month and decodes two day digits for every record. Short jobs and widely scattered dates can spend more on allocating and indexing tables than they save. All tables are local to the call.
