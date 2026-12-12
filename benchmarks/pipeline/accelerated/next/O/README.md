# Two scoreboards for a card tournament

Thirty-two fictional clubs play six rounds at 16 tables. Each table has
two partnerships, east–west and north–south. They play eight deals per
round with nine tricks per deal. A shared advantage for each deal and a
strength adjustment for each club drive the simulated outcomes.

`stream.cases(seed)` returns two views of the same results. For each
`(names, frames, writer_factory)`, build a writer with
`writer_factory(names)`. Its `encode(values)` accepts one full tuple
and returns an immutable ASCII JSON array of label and value pairs with
one final newline. Labels are distinct strings. All strings have at most
2,048 code points. Both factories sort the raw labels before quoting.
Unsorted inputs require a permutation on every call.

## Deal board

The board shows two integer counts per table after every deal. Each
count is a plain integer from 0 to 9. All labels must have equal widths
after ASCII JSON quoting. The generated labels follow `table.01.ew`
and `table.01.ns`.

The writer builds a byte array with a zero in each score position. If a
quoted label takes L bytes, the first digit is at offset L + 3. The
distance to the next digit is L + 5, counting a digit, four punctuation
bytes and the next label. A byte translation converts the scores to ASCII.
One strided assignment replaces all digits, then a copy preserves the
snapshot for the caller.

## Club standings

All clubs start with zero points and update as each match result arrives.
A win earns two points and a draw earns one. Ties favour more wins,
then alphabetical club order. Each rank displays a club name, its last
result, a points badge and a win–draw–loss record. All four are strings
prepared for display, such as `Amber Kites`, `W 40-32`, `2 pts` and
`1-0-0`. When ranks move, the same label can refer to a new club.

Values must contain only printable ASCII characters from U+0020 through
U+007E, excluding double quotes and backslashes. These characters need
no JSON escapes. The writer alternates quoted layout fragments with
slots for the values, replaces all slots together and joins the strings.
It retains one set of values. Use a JSON string encoder for unrestricted
names. Both specialists trust their input types and rewrite every field.

## Reproduce

Run `python3 -B -bb check.py` with Python 3.10 or later. The check compares
every reply with sorted compact `json.dumps`, including reordered layouts
and escaped labels. It reconstructs the rotating matchups and checks the
standings against the actual trick totals.

| View | Seed | Fields | Frames | Output bytes | Changed fields / possible |
| --- | ---: | ---: | ---: | ---: | ---: |
| Deal board | 1 | 32 | 48 | 27,744 | 1,238 / 1,504 |
| Deal board | 2 | 32 | 48 | 27,744 | 1,274 / 1,504 |
| Club standings | 1 | 128 | 97 | 345,769 | 2,283 / 12,288 |
| Club standings | 2 | 128 | 97 | 345,750 | 2,217 / 12,288 |

The last column counts changed positions between consecutive reports.
There were no identical adjacent reports. These are data characteristics
only. The checks do not measure speed.
