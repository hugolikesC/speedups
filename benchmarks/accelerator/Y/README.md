# Reserving printer time for interleaved job lists

A print farm displays the reservation length of every file in a queue.
Two files with the same print settings still need separate entries and
separate setup charges. Each job starts with a loaded tray. There is no
setup carried over from a neighboring job. Each frame returns whole
minutes in the original order, including duplicates.

## Ticket and calculation

The synthetic job ticket uses 21 bits. Bit zero is the least significant.

| Bits | Meaning |
| --- | --- |
| 0–9 | Copies minus one, giving 1 to 1024 copies |
| 10–15 | Pages per copy minus one, giving 1 to 64 pages |
| 16–17 | Plain, coated, card or recycled stock |
| 18 | Duplex printing |
| 19 | Colour printing |
| 20 | Stapled output |

The stock table supplies tray size, initial loading time, reload time
and sheet rates for each print mode. Preparation adds one second per
monochrome page or three per colour page. Stapling adds twelve seconds
of preparation and two seconds per copy.

Every copy starts on a fresh sheet. A duplex copy uses half its page
count rounded up. The tray holds only whole copies, with a further limit
of forty sets for the stapling bin. For q copies and capacity C, the
number of stops is floor((q − 1) / C). There is no stop after the last
set. Running time is total sheets times 60 divided by the sheet rate,
rounded up to a second. The score includes this time, setup, reloads
and finishing. The final stage rounds up to a five-minute reservation.

For example, 358 single-page monochrome copies on plain stock take 31
seconds to prepare and 269 seconds to print. The reservation is five
minutes. One more copy brings the score to 301 seconds and reserves ten
minutes.

## Workloads

The ordinary board revisits four service queues in varying order over
eight rounds. Each visit removes completed jobs, adds incoming work and
revises some quantities. Handbills, instructions, manuals and catalogues
use different standard settings. Recently seen tickets often recur after
several unrelated frames. The adverse workload consists of 28 fresh
intake lists with custom quantities, lengths and finishing choices.

| Stream | Jobs | Distinct tickets | Distinct setups | Returning jobs |
| --- | ---: | ---: | ---: | ---: |
| Ordinary 1 | 4970 | 377 | 36 | 4030 |
| Ordinary 2 | 5031 | 373 | 36 | 3928 |
| Adverse 1 | 4909 | 4897 | 1665 | 11 |
| Adverse 2 | 5007 | 4996 | 1679 | 8 |

A returning job here is an occurrence of a ticket seen earlier but
absent from the immediately preceding frame. The counts describe work
available for reuse. They do not measure elapsed time.

## Two levels of reuse

The specialist remembers final minutes by ticket across all frames of
one call. Each new setup gets a calculation plan indexed by the eleven
bits above the quantity. A quantity change leaves the sheet rate, tray
capacity, per-copy costs and preparation unchanged.

Let H be all whole seconds of overhead, R the sheet rate and T the
number of sheets. The least integer block count b that covers the score
satisfies 300b ≥ H + ceil(60T / R). Because 300b − H is an integer, this
is equivalent to 300Rb ≥ RH + 60T. The plan therefore folds both rounding
steps into one division. It stores the scaled setup with a 300R − 1
rounding adjustment, the scaled per-copy and reload terms, capacity and
divisor. The setup is charged again on every job.

After a frame with at least seven eighths new tickets, the next long
frame tests its first sixteen requests using the ticket cache. If at
least fourteen are misses, the remaining jobs use the plans directly.
The prefix produces actual replies. Each later frame can resume full
caching when reuse returns. An unrepresentative prefix can miss useful
reuse or retain cold entries. Either path uses the same exact arithmetic.

A general runtime could cache the observed output of a pure pipeline
across nonadjacent frames, then allow a separate key for a reusable setup
stage. When full inputs vary, it could reduce full-result caching while
keeping setup reuse. This requires a correct declaration of which inputs
determine setup. Changing device settings would have to participate in
that key. This implementation allocates 2048 plan slots per call and can
retain one entry per distinct ticket, in addition to all required output
positions.

Run `python3 -B check.py` for direct evaluation of every frame, explicit
rounding and reload examples, a change in reuse patterns and checks of
all 2048 setups at eight quantities each.
