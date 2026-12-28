# Free-throw statistics for a rolling practice report

A facility reviews the last two weeks of shooting drills every week.
The first export already gives the totals needed to compute the shooting
percentage and the longest streak of makes in any one drill. Each update
drops one week and adds another. The retained week moves to the start
of the new export. The reader receives complete byte strings with no
positions or edit descriptions.

## Format and answer

One byte records each shot. A 1 is a make and a 0 is a miss. Values from
2 through 255 separate drills, so unknown codes also stop a streak. Consecutive
separators each count and score no shots. All byte strings are valid,
including empty input and fragments of a drill.

`scan(data)` returns six integers in order. They count makes, misses,
separator bytes, the longest run of makes, the opening run and the closing
run. For example, `bytes([1, 1, 0, 1, 255, 1, 1, 1])` gives
`(6, 1, 1, 3, 2, 3)`. Empty input gives six zeros.

`merge(a, b)` adds the three counts. A longest run either stays in one
piece or joins the closing run of the left piece to the opening run of
the right piece. The opening run extends into the right only if the left
contains no misses or separators. The closing rule is symmetric. These
rules describe concatenation exactly, so all groupings give the same
result. In the example, a split after six bytes cuts the final run into
one make and two makes. Merging recovers all three.

## Data and manual implementation

`cases(seed)` generates six snapshots from seven synthetic weeks. Each
day has 20 to 26 drills of 50 shots. A drill has a fixed make probability
drawn from 45 through 90 percent in whole percentage points. Byte 255
separates drills. The report aggregates all attempts and makes no
distinction between courts.

The scan maps every non-make to zero and splits the resulting bytes into
runs. The independent reader returned by `special()` counts the shots
and searches a similar byte string in `apply(data)`. It starts with the
longer boundary run and searches the interior only for a run that could
beat it. At the first match it finds the next stop, updates the record
and resumes beyond the stop. Skipped runs cannot improve the record.
The reader retains no prior export. It pays for a fresh scan, a working
byte string and search patterns on mixed input. An export with many
successively longer runs requires repeated searches.

Run `python3 -B check.py` for a shot-by-shot reference, split and
associativity checks, arbitrary binary input and saved replies.
