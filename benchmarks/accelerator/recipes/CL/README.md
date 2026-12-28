# Which library jobs should the floor team start next?

A public library keeps a text plan for one service day. Each refresh supplies the entire plan. The desk highlights up to five active jobs and shows their destinations. For each revision the answer is an ordered tuple of `(start, end, station)` entries. The offsets select the complete marker in the current text, counting characters from zero and excluding the end.

A marker such as `PREP[ROOM 20 by 09:30 at F3-02]` asks for 20 chairs by half past nine on the third floor. The uppercase marker starts at a word boundary and uses single spaces as shown. The count is 1 through 99 without a leading zero. The deadline is a valid two-digit hour and minute on a 24-hour clock. A station consists of F, a floor from 1 through 6, a hyphen and two digits. Completed jobs marked DONE and malformed tags are ignored.

## Dispatch rule

Subtract the estimated preparation time from the deadline in minutes.

- LABEL takes four minutes plus two for each group of up to eight shelf labels.
- HOLD takes three minutes plus two per requested book to stage for pickup.
- ROOM takes eight minutes plus one for each pair of chairs, rounding up.

Round the resulting latest start down to a quarter hour. Earlier quarters go first. Within a quarter, the plan's order breaks ties, including at the fifth job. Two identical markers are separate jobs. An empty queue gives an empty tuple.

## How the two stages fit together

The direct path scans each revision with a compiled expression and uses a stable sort. The integrated path sends one complete revision at a time to the same search object. Its captures supply the job, quantity, hour and minute to `map`. The `then` stage converts the latest start to a negated quarter number so that `top` selects the earliest dispatches. A short queue uses its actual length as the ranking width.

Station and offsets do not affect preparation time. The program can reuse a calculation after a station change or a longer heading moves all the markers. It resolves the winning match indices against the current search hits so the highlights and destinations follow the edit.

The local stream revises station assignments, completes jobs, changes notices and sometimes refreshes an unchanged page. The turnover stream opens different daily plans. Exact repeats can reuse all matches. Even a one-character change can require a fresh scan. Materializing captures, constructing the input tuples and maintaining rankings can dominate these inexpensive scheduling calculations.
