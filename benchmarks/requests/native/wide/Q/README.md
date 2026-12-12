# Rain gauge map

`workload.cases(seed)["rain-gauge-map"]` supplies 128 frames of synthetic
telemetry. Each of 32 regions has a 16 by 16 grid of gauges. A site uses
its primary reading or, if that is missing, the spare. Zero means dry.
Two missing readings yield `None`. The 16,384 inputs hold all primaries
followed by all spares. Each is an integer in tenths of a millimetre per
hour or `None`.

Sites use quadtree order. Every aligned group of 4, 16, 64 or 256 sites
covers a square. Questions 0 through 8,191 return site readings. The first
peak question for each tile size is 8,192, 10,240, 10,752 and 10,880
respectively. Add 2,720 to a peak ID for its reporting count or 5,440 for
its status. The peak ignores missing values and is `None` for an empty tile.
A missing peak gives `offline`. A peak of at least 80 gives `heavy`.
Only the remaining cases need coverage, with `partial` below 75 percent
and `normal` otherwise. These are synthetic display rules.

Each visit opens a fresh 255-report map, inspects a 64-site square, checks
regional statuses and revisits the square. Eight visits include buffered
uploads of 256 primary readings. Four replace the status page with an idle
frame where the primary relay drops out after a spare refresh.

The specialist keeps both raw channels and a flat table of current answers.
It records spare edits even when the primary hides them. If the selected
reading changes, only the four tiles containing that site can change. The
specialist invalidates each independently because a larger tile can be
cached without its children. A count of cached tiles per region lets uploads
into cold regions skip invalidation work.

On a miss, `max` and `list.count` reduce the contiguous site slice and fill
all three reports together. A private integer below the input range stands
for missing sites. Setup and storage are linear in the table sizes. Each
edit checks at most four tiles. Each cold reduction uses up to 256 readings.
Overlapping cold tiles rescan some sites. The approach relies on aligned,
fixed tiles and integer readings.

Run `python3 -B check.py` with Python 3.10 or later. A fresh recursive memo
checks 18,668 answers per seed. All 16,352 questions are reached, including
nested calls. Seeds 1 and 2 reach 38,118 and 38,082 distinct question and
frame pairs respectively. Additional cases probe threshold ties, idle edits,
hidden spares, duplicate requests and independent instances.
