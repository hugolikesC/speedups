# Workshop dates and ISO week filing labels

A workshop files job cards under the week in which work finishes. Each order has an identifier followed by a vertical bar and an ASCII calendar ticket. The ticket gives the release date, seven opening flags from Monday through Sunday and the number of open days required. The identifier keeps separate orders distinct. The printer needs only the ticket bytes. Replies follow order position, so identical labels can go on different cards.

Each 1 marks an open day and each 0 marks a closed day. The release date counts if the workshop is open. The weekly pattern repeats without holiday exceptions and includes at least one open day. Durations are positive. Release dates use YYYY-MM-DD and both endpoints must fit the Gregorian date range supported by Python.

For example, `WO0000000000001|2024-12-28/1111100/2` is released on Saturday. The two open days are Monday and Tuesday. Its label is `2024-12-30 to 2024-12-31 (ISO 2025-W01)`. The ISO week belongs to 2025 even though both dates fall in December 2024.

## Computing a label

The direct conversion rotates the calendar to start on the release weekday and lists the open offsets in that seven-day span. The first offset gives the start. Dividing the duration minus one by the number of open offsets gives complete weeks and an index into the same list. This counts the last open day inclusively without walking the entire interval.

The batch implementation reads the ASCII text directly and keeps one label per distinct ticket. It parses each release date once. Orders with the same weekly pattern and release weekday share an offset list, even in different months. An open release day already supplies the start text. Two more dictionaries store formatted start dates and completion labels by their respective dates. This lets orders with different durations share work even when every ticket is distinct.

All dictionaries start empty and last only for one batch. If most dates, calendars and tickets differ, lookups and storage may cost more than direct conversion. Dictionary storage grows with the number of distinct tickets and calendar components, in addition to the ordered output.

## Synthetic orders and checks

The generator combines 364 release dates, eight schedules and 20 durations. The step of 1,481 is coprime to their product of 58,240. This gives a pool of distinct tickets for any requested size up to 8,192. Order number i within a batch, counting from zero, takes ticket i modulo the pool size. Each order gets its own identifier.

The checks compare both implementations with a day-by-day calendar walk. They cover all nonempty weekly patterns, releases on every weekday, leap day, ISO year boundaries, mixed batches and reordered requests.
