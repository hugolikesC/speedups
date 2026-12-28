# Responsive contact sheets for target BB

A gallery review pane shows a queue of thumbnails from several albums.
Clicking a thumbnail should locate its cell on its original album sheet.
The album cover occupies slot zero. Other tiles keep their original slot
numbers even when the review queue omits them.

The `pack` operation maps a slot to its zero-based row and column by
integer division and remainder. For example, slot 13 is at row 2, column 3
on a five-column sheet and row 3, column 1 on a four-column sheet.
Every request returns all coordinate pairs for the loaded queue prefix,
in queue order.

## Two uses

- **Ordinary** follows pending images in album order across 8–10 albums
  of 22–36 images. The queue omits images already reviewed.
- **Adverse** collects 4–8 favorites apiece from 28–36 larger albums.
  The queue mixes their original positions in a separate review order.

Both jobs load up to 48 more entries before each of eight window drags.
Each drag produces 5–8 snapshots. A sheet has a fixed thumbnail pitch,
including spacing, and its column count is the available width divided
by that pitch, rounded down. All pitches fit the narrowest window.
A resize can therefore change many settings together. The queue and
source slots remain fixed. This differs from independent supplier edits
on interleaved order quantities. In particular, several albums can have
the same geometric layout.

## Specialist

The specialist discovers runs of consecutive slots within one album.
For each starting slot and column count it grows a list of coordinates
only as far as requested. Albums can share that list because the geometry
depends only on those two integers. A shorter request copies the required
prefix into the output. No later requests are inspected.

If the number of runs already exceeds a quarter of the record count,
the final average run length cannot reach four. The specialist abandons
the index and uses direct division. The threshold is a heuristic. Scattered
favorites can pay for discovery without using any template. Many distinct
widths or starting slots can make the cache expensive. Other operation
tags supported by BB use direct evaluation.

Setup examines at most all records. Each call pays for its own index,
coordinate lists and complete reply tuples. With expected constant-time
dictionary access, the work is linear in records, requests and returned
positions. Auxiliary space is linear in records plus cached coordinates.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or newer.
Checks cover both seeds, exact types, changing widths, empty and shrinking
prefixes, hidden tails, duplicate slots, interleaving and retained answers.
