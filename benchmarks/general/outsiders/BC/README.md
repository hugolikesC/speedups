# Conference agenda previews for BC

A programme editor needs the milestone times for talks in several rooms.
The BC sensor operation can calculate them because one talk normally
starts where its predecessor finished. The first talk in each room starts
at a fixed time, independent of the room listed before it.

Each five-field row holds an optional opening time in minutes after
midnight and four durations in minutes. The outputs mark the end of room
turnaround, introduction, presentation and questions. For example, an
opening at 540 followed by durations of 5, 2, 15 and 5 gives 545, 547, 562
and 567. The next talk in that room starts at 567.

## Two editing sessions

Both jobs start with the same 12 rooms, each with 9 to 12 talks. Slots
stay fixed. Each request applies its replacements in order and asks for
all milestone tuples through a specified position in the room list.

- **Ordinary** starts with a full agenda. The editor makes 24 changes,
  previewing through the edited room after each one and reviewing the
  entire schedule every sixth change. Exchanging adjacent talks preserves
  their combined duration. Moving a minute to or from questions can change
  a milestone while leaving the finish unchanged. Revising a presentation
  length can shift all later talks in that room.
- **Adverse** starts with a full agenda and tries eight consecutive
  turnaround allowances across every slot. Each request replaces every
  row and asks for the complete schedule.

The schedule has positive durations, unequal room lengths and adjacent
exchanges. The original packet example uses signed deltas, periodic
anchors and scattered corrections. The global edit instead tests dense
changes even though there are frequent independent starting points.

## Application control

The specialist keeps the latest milestone tuples and two byte arrays
marking room openings and edited slots. All slots start pending. A write
updates both markers at its position. For the first pending slot inside
the requested prefix, the specialist rebuilds from there to the next
opening, then clears that span. It repeats until the prefix is clean.
A later opening provides an independent starting time. Each repair thus
covers every possible downstream effect within that room.

This uses only the initial schedule and edits received so far. It accepts
changed openings and uses zero if the first row lacks an anchor. Setup and
scratch space are linear in the number of slots. Each edit takes constant
work. Each report scans flags, recalculates affected room suffixes and
copies the requested output references into a tuple. A partial report can
cause work beyond its last visible slot. Even an edit that preserves the
finish time causes the rest of that room to be rebuilt.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later.
The checks compare all four methods with a full cumulative sum, including
short reports, repeated writes, moving openings and saved replies.
