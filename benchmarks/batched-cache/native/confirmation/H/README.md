# A local weather dashboard and daily gauge reports

`cases(seed)` yields two independent streams in the order below. Both use
invented weather readings. Setup builds the request lists and read-only
tables of raw observations with locally seeded generators. Setup is untimed.
Each lookup computes its answer from a fixed snapshot.

## h-dashboard

A three-by-three map has nine districts with nine thermometers each.
Every visit opens a home district, two of its neighbors, then home again.
Each page requests three pinned stations followed by the nine map cells
in row order. A pin can also appear in the grid. The 18 visits produce
72 lists and 864 requests, with fresh strings for repeated IDs.

A key such as `T07` asks for the change over one hour in tenths of a
degree Celsius. Subtracting two readings is cheap. A missing reading
gives `None`. Pages share a snapshot, so revisiting a station always
refers to the same hour.

## h-gauge-reports

Each of 24 gauges gets a chronological list of 28 days. All 672 queries
are distinct. For example, `G03/D09` returns three comma-separated integers
giving the daily total, the number of wet hours and the largest three-hour
total. Rainfall amounts use tenths of a millimeter. The calculation scans
24 hourly readings and updates a rolling sum.

Showers can overlap or miss a gauge. Each day ends at midnight, and no
window crosses that boundary. The generated patterns illustrate data
access and do not model a particular climate.

## Reproduce

Use CPython 3.10 or later with the standard library.

```sh
python3 -B check.py
```

The checks cover seeds 325741 and 918353. They verify page order, fresh
IDs, repeatability and exact result types. They recover the later
temperature by addition and check every three-hour window directly
against the raw readings.
