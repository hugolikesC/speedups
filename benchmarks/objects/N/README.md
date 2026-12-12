# Calendar search results

A search across a fictional arts programme returns 100 occurrences over ten
weeks. Ten titles recur on a weekly schedule. The calendar view lists results
in time order. Once per week, opening a result promotes its admission fields.
Finally the same search is grouped by space, with venue fields first.

That produces **210 fresh dictionaries**. Ten times, consecutive dictionaries
compare equal but have different insertion orders and require different JSON
bytes. All 100 occurrences also reappear in a different field order in the
venue view. Sorting by venue orders the results. Each result retains its own
key order.

## Data

Each hit has a title, category, start, end, all-day flag, space and status.
The other 25 keys vary with the programme, location, admission rules and
schedule changes. A missing `places_left` field means there is no seat count
for this result. An explicit `null` means inventory is unknown, and zero
means sold out. Retimed events preserve the previous start.

Dates use fictional venue-local time in 2044 with no time-zone conversion.
All-day events have an exclusive end date. The programme includes a leap day,
late screenings crossing midnight, multilingual titles and catalog fields,
combining accents, quotes, a backslash and a line break. No people, accounts,
contact details or external identifiers are involved.

## Reproduction

Run `python3 -B -bb check.py` with the Python 3.10+ standard library.

```python
from records import cases

hits = cases(1)["calendar-search"]
```

| Seed | Fields | Key sets | Ordered layouts | Key set changes | UTF-8 bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 2,889 | 35 | 78 | 171 | 58,468 |
| 2 | 2,872 | 33 | 72 | 173 | 58,261 |

Changes compare adjacent records. The check verifies dates, recurring titles,
inventory, exact scalar types and key order after a JSON round trip. It hashes
the ordered sequence of compact UTF-8 replies with each byte length prefixed
as a four-byte big-endian integer. These are input and size checks only.
