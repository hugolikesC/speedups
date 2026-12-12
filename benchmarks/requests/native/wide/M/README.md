# Arrangement preview

A music editor shows eight tracks across 24 sections of eight bars each.
The synthetic arrangement reuses 384 one-bar clips. Each bar is an editable
region with its own clip assignments, layer switches and timing offset.
The preview shows note starts on a sixteenth-note grid. It omits pitch,
sustain and audio mixing.

`workload.cases(seed)["arrangement-preview"]` returns
`(initial, count, compute, frames)`. Apply the edits on each page before
answering its ordered questions. The source inspector and the timeline can
both request the same row.

## Inputs and questions

There are 9,792 editable integers. The first 6,144 hold 16 velocities per
clip, from 0 for a rest to 127. Region `r` starts at `6144 + 19*r`. Its
first eight inputs are primary clip IDs and the next eight are layer IDs,
all in 0–383. Two masks in 0–255 enable tracks and layers respectively,
with bit zero for the first track. The last input rotates the whole bar
right by 0–15 steps.

Questions 0–383 return the source clips as 16 bytes each. Region questions
start at `384 + 20*r`.

| Offset | Result |
| --- | --- |
| 0–7 | One 16-byte row per track, or `None` when muted |
| 8–15 | Number of occupied steps on each track |
| 16 | Maximum velocity at each step, as 16 bytes |
| 17 | Number of tracks with a note start at each step, as 16 bytes |
| 18 | Total note starts in the region |
| 19 | Maximum simultaneous starts in the region |

An enabled layer takes the larger velocity at each step. Two coincident
starts on one track count once. An enabled silent clip is a row of zeroes.
A muted track skips both clip reads. Questions `4224 + 2*s` and
`4225 + 2*s` give section `s` its total starts and peak simultaneous starts.

## Direct implementation

`special(initial, count, compute)` implements this layout directly. It
builds complete regions on demand. A reverse index links clips to the
regions using them. A note edit invalidates those regions and their section
summaries. Changing references or switches detaches the old links before
overwriting the inputs. The next render registers the selected clips again.

The editor also packs a clip’s occupied steps into a private integer, one
byte per step. Bitwise OR combines layers. Adding the eight track patterns
cannot carry between bytes, since each step contributes at most eight.
The editor rotates the resulting count row once. A single-track request
can pay for a whole region, and editing a widely shared clip can invalidate
many regions.

## Check

Run `python3 -B -bb check.py` with Python 3.10 or newer. The check compares
the direct board with a fresh recursive memo on every page. It also rebuilds
track rows by indexing the original notes, and tests shared sources, aliasing,
empty requests and reversed edit order.

Both seeds issue 12,960 requests on 102 pages and reach all 4,272 questions.
The first pass mutes a track in each section. Background edits change its
layer assignment. All 24 tracks return after gaps of 48–53 pages, when the
editor auditions the layered arrangement. These are synthetic edit sessions.
