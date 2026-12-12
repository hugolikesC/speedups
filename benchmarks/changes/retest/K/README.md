# Meter revisions and conveyor scans

`cases(seed)` generates two in-memory edit streams from invented data using local instances of `random.Random`. Both begin with a redraw of the initial state. Apply every edit in a frame before answering its requests. A value of `None` in an edit removes a key.

## k-meter-peak

An operator reviews a moving chart of three meters. Each chart point gives the highest 15-minute mean power in the preceding hour, rounded to the nearest watt. A point at slot `t` covers five-minute observations `t-12` through `t-1`. Any three consecutive readings can form a mean. A gap breaks the sequence and a window with no complete triple returns `None`.

Nine reviews each withdraw a suspect block, import provisional backup readings, then restore corrected primary readings and remove the backup. Only a missing primary causes a backup lookup. Neighboring chart points overlap, and the chart advances one column per review.

## k-scan-age

A board shows 36 conveyor lanes. Each answer is the number of seconds since the latest accepted parcel scan at the end of the last closed minute. Only the latest 15 complete minutes count. No accepted scan in that interval gives `None`.

Each packet contains bytes ordered by second. The low six bits encode seconds from 0 to 59 and bit 6 marks rejection. The search works backward and stops at the first accepted scan. Busy and quiet lanes therefore read different amounts of history. Closing a minute advances the entire board and expires old packets. Late arrivals can also revise one lane without moving the clock.

## Checks and scope

Run `python3 -B check.py` on Python 3.10 or newer. The independent checks enumerate complete power triples and accepted event timestamps, test window boundaries and replay three seeds. Add `--time` for direct replay medians over nine runs after two warmups. Timing includes copying state, applying edits and producing every output list. It excludes generation and validation.

The fixtures model a short review session and a single shift with one-second timestamps. They assume complete edits and already ordered packets. They omit ingestion, physical sensor modeling, networking and rendering.
