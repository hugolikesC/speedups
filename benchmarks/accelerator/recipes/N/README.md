# Plan a workshop pick list from editable request logs

A community workshop keeps a text queue for each material. One submitted
request needs one unit of stock and one reserved tool slot. Each material
has its own bins and bookings, so the desk can plan each queue independently.
A frame shows the current plan. It never consumes inventory or commits a
booking on behalf of the next frame.

Each input is `((pages, supplies), frames)`. The pages pair material names
with byte logs in display order. Supplies pair field names with their
values. Material names are unique and contain no slash. The `/tool` suffix gives a
tool and its reserved start times in chronological order, in minutes from
midnight. Each of `/home` and `/extra` gives a bin location and a nonnegative
stock count. Each frame pairs sequential byte edits with absolute supply
replacements. An edit `(material, start, end, replacement)` replaces the
half-open range in the latest version of the named log.

## From a line edit to a plan

A line counts as open if it begins with `[ ]` followed by a space and
ends in LF. A final line with this prefix and no LF is a draft. An inline
marker is ordinary text. One `scan` per log tracks a partial prefix, a
recognized open line or a line to skip. It scores one on LF in the open
state. The terminal state supplies the draft flag. Appending just LF
can therefore change both values. Explicit splices let the scanner reuse
unchanged stretches when the incoming state agrees.

The pair of count and draft flag becomes a field for `watch`. A card
reads bookings only for nonzero demand. It consults the home bin only
when slots exist and the extra bin only for a shortfall. Changes to
unused bins can leave a cached card valid. The desk sees one card per
material in setup order. Each gives the material, submitted count, draft
flag, nonempty bin picks, tool and earliest usable slots or `None`, number
waiting for a slot, and number with a slot but no stock.

The local stream types, submits and closes requests with supply changes
in between. Turnover replaces whole queues and their supply records.
The direct path uses built-in byte counting and a final-line check on
changed logs, then rebuilds all cards. Such operations can be cheap.
Scan setup, whole-log replacements, dependency maintenance and small
boards can outweigh reuse.

Run `python3 -B -S check.py` with the package on `PYTHONPATH`. The checks
include a hand-worked queue, a separate line-splitting allocation model,
both generated streams and multiple accelerator strategies.
