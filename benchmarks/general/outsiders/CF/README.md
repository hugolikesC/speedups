# Peak staging space during a map export

Target CF supplies an ordered single-machine scheduling operation called
`jobs`. The same recurrence gives the disk space required to export a
collection of raster files. A planner revises one file at a time and
needs the peak space for the whole proposed export after every revision.

## Why the operation fits

A record gives temporary scratch space and compressed source size in
4 KiB pages. All sources start on the staging volume. The exporter
processes them in order, keeping the current source until its temporary
files can be removed. It then releases that source before starting the
next file. The destination occupies a separate volume. These estimates
exclude parallel work, persistent intermediate files and filesystem
overhead.

At file i the footprint is its scratch space plus the sizes of all
sources from i to the end. The maximum of these footprints equals the
scheduling answer. Appending a file of size b adds b to every earlier
footprint and introduces a new footprint of scratch plus b. The new
peak is therefore the larger of the previous peak and the new scratch
requirement, plus b. The empty sequence has peak zero.

For example, the three pairs (4, 10), (20, 5) and (2, 8) give footprints
27, 33 and 10. Increasing the first source to 18 pages moves the peak
to the first file at 35. Increasing the last source to 11 pages raises
the peak to 38. Repeating that edit leaves it at 38.

## Workloads

* **Ordinary** starts with 13 to 16 rows of 14 map tiles. Six patches
  replace runs of four to seven neighboring tiles, one edit per tile.
  A tile has 256, 512 or 1024 pixels per side. Its temporary footprint
  holds one or two raw RGBA planes. Source sizes model compression to
  12 through 55 percent of a plane, rounded up to whole pages.
* **Adverse** stages 240 to 305 highly compressed masks followed by a
  large overview sheet. The proof cycle revises one mask and resizes
  the overview. Two edits leave little opportunity to amortize an index.
  The large final sheet also forces the specialist to inspect the tail.

The scheduling example uses release times that tend to increase with
queue position. In this use, spatial resolution and compression drive
both fields. The ordinary edits are local. The adverse sequence puts
a large temporary demand after many small files.

## Specialist

The specialist tracks total source size. Its excess space requirement
is the largest difference between a file's scratch size and the pages
already released before it. During a forward scan, once released pages
plus the best excess reach an upper bound on all scratch sizes, no
remaining file can improve that excess.

The upper bound starts at the maximum scratch size and only increases.
The scan saves the sum of released pages and best excess as its
certified bound, which may exceed the largest scratch size seen.
An edit beyond the scanned prefix can update the total alone if the
new scratch size stays within the certified bound. Earlier sources and
the prefix excess are unchanged. All other effective edits rescan from
the start. The method uses only current and past records. A removed
outlier can leave the upper bound loose. Setup and worst-case rescans
are linear in file count. A covered tail edit takes constant work.
Storage includes a copy of the records and all ordered answers.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or newer.
The check uses an independent reverse scan of the physical footprints.
