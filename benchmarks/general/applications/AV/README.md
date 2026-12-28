# Daily transit service revisions

A planner compares complete departure sheets as the first and last trips
of a service day change. The report counts full passenger runs, short
turns, depot movements and cancellations. It also counts all closed lines,
so the planner can identify how many lines lack a recognized ending.

Each synthetic sheet lists time, route, direction, trip number and status,
separated by tabs and terminated by LF. The model covers eight routes in
both directions, with shorter headways during the peaks. A blank preview
and a first draft precede 28 revisions. Each revision adds, removes,
retimes or reclassifies trips near opening and closing. Some revisions
also change daytime trips. Every snapshot is a complete byte string.

## Exact summary

The answer is a tuple of the LF count, a tuple of four status counts,
the first four bytes and the last four bytes. Short fragments retain all
available bytes at each end. The status order is RUN, SHT, DPT, CXL.
A status counts only when immediately preceded by a tab and followed by
LF. An unfinished line contributes nothing to the counts. Other fields
are opaque, so this summary works on binary fragments and does not check
the validity of times or trip numbers.

For example, `b"X\tRUN\nY\tCXL\nZ\tSH"` has two closed lines and status
counts (1, 0, 0, 1). Appending `b"T\n"` closes the short turn. The counts
become (1, 1, 0, 1).

Each status marker is five bytes long and cannot overlap another marker.
A marker split by a join is wholly contained in the last four bytes on
the left and the first four on the right. Neither fragment alone can
contain a marker. Adding the counts from this join to the two existing
summaries therefore counts each occurrence exactly once. Keeping the new
outer fragments makes merging associative. The empty summary is the
identity.

## Manual implementation

Each instance retains one daytime block and its summary. It looks for
the first LF followed by `07:` and the last LF followed by `20:`. The
block begins just after the first of these line breaks and includes the
second break. On later sheets the client
checks exact byte equality at the previous offset, then tries the morning
anchor again if the block moved. A changed block requires a fresh summary.
Small sheets and unsuitable boundaries use a full scan.

The client counts markers in the two outer ranges with four bytes of
overlap into the cached block at each end. This includes every marker
crossing a boundary while excluding all markers wholly inside the block.
LF counts require no overlap. The method includes block discovery, copying
and comparison. It retains up to one sheet of bytes and still has linear
worst-case work per update. Frequent daytime changes can waste that work.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
Checks use a separate line parser, both seeds, arbitrary binary fragments,
two- and three-part joins, separate clients and retained results.
