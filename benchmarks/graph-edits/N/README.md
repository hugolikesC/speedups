# Help pages and departure exports after edits

`workload.cases(seed)` builds two fixed computation graphs from synthetic
data. Each case supplies an input tuple, a tuple of computations and their
parent indices, an ordered tuple of targets and a list of input edits. The
first edit is empty. Every frame asks for the complete target tuple.

Case | Inputs | Nodes | Targets | Frames | Full node evaluations
---|---:|---:|---:|---:|---:
`n-help-preview` | 252 | 960 | 72 | 73 | 70,080
`n-departure-export` | 261 | 692 | 33 | 73 | 50,516

## Editing a help centre

Twelve sections each have four articles. Every article has a heading,
three paragraphs and an optional tip. The graph normalizes whitespace,
escapes HTML and reuses a heading link in the contents and on two other
pages. The first 48 targets are UTF-8 page fragments. Each section then
contributes its UTF-8 contents fragment and a word count for the body
text and tips.

An editor visits nine articles. A save changes at most two inputs. A
heading edit changes four targets, including the two referring pages.
Changing only whitespace can leave the whole preview unchanged. The
sequence includes undo, unchanged saves and refreshes. The links use
fixed article numbers, so title changes never require rewriting URLs.

## Updating departure boards

Ten lines each have eight scheduled services. The clock advances by one
simulated minute per frame from 08:00 through 09:12. All 80 countdowns
depend on it. Every six minutes a forecast feed replaces the delays for
services scheduled at or after the current minute. Occasional platform
changes arrive separately.

Each line contributes a UTF-8 CSV file, a count of remaining departures
and the minutes to the next one. The last three targets are the clock
in minutes after midnight, total remaining departures and the nearest
wait across all lines. Due services count with wait zero. An empty queue
has a next wait of `None`.

The files retain all services in scheduled order, including departed and
cancelled rows. A missing delay denotes cancellation and leaves the
expected time blank. A later forecast may reinstate a service until its
scheduled minute. The line list and timetable are fixed for the session.

## Check

Run in this directory with Python 3.10+ and the standard library.

```sh
python3 -B -bb check.py
```

The check covers seeds 1 and 2. It verifies graph dimensions, earlier
parents, reachability, edit indices and value bounds. It calls every
node again with reconstructed arguments and checks all ordered targets
against direct HTML and CSV renderers. The cases cover in-memory
preparation and rendering. They exclude file writes, network delivery
and changes to the graph structure.
