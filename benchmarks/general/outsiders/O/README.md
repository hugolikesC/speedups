# Stereo particle tracks in a flow tank

This application uses the `meeting` operation from byte-column trial O.
Three synchronized cameras observe tracer particles. A measurement of motion
needs at least two of the same cameras to see a particle in both frames. A
change in viewpoint might look like motion. Both frames must also lie inside
the sampling region. If only A and B see the first frame and only B and C
see the second, the track fails even though each frame has two views.

Each block holds one eight-frame burst. The first three byte columns record
visibility and the fourth records membership in the sampling region. Byte i
refers to particle i across all four columns. Bit zero marks the first frame.
An output bit at position j selects frames j and j + 1, so bit seven is always
clear. Particle identities have already been matched across views. The task
starts with these masks and returns every particle's result in order.

## Two sampling patterns

* **Ordinary** uses five full views with 96 to 175 particles per burst.
  Particles take 6 to 12 frames to cross the region.
* **Adverse** examines 14 narrow strips with 4 to 16 particles each.
  A crossing takes 2 to 4 frames. Each strip needs its own ordered reply.
  A table of 256 pair masks per block can cost more work than a short row
  loop. These small blocks also take the trial's fallback path.

The data are synthetic. Each burst has a common transit duration. Arrival
times are sampled uniformly among crossings that overlap the burst, including
partial crossings at either end. For each particle and camera, the whole
burst has a clear view with probability one half. Otherwise the camera loses
a contiguous interval of one to three frames, clipped at the burst edges.
The runs introduce correlations between frames. The calendar example draws
each opening mask independently and puts the whole schedule in one block.

## Specialist

`special` packs each column with the first byte least significant. For a
packed value v, the bits shared by v and v shifted right once mark consecutive
observations. The shift can pair frame seven of one particle with frame zero
of the next. Clearing bit seven in every byte of the region result excludes
all such pairs. The remaining operations act independently at each bit.
An empty region result allows the camera calculations to be skipped.

For each candidate start, take camera A's vote and invert it if both B and C
disagree with A. This gives a majority of the three two-frame votes. Intersect
that result with the region starts and unpack exactly the original byte count,
including trailing zeros. Each block pays for its own mask, conversions and
reply. No state crosses requests. The method also accepts mixed requests with
the other three trial operations, which the particle cases do not exercise.

Packed shifts avoid a per-block lookup table but move data through temporary
integers. Their work and scratch space grow with block width. A simple loop
may suit a very small block, and a table reused across blocks may suit larger
requests. Each byte must describe a separate eight-frame sequence.
Tracking between bursts would require additional information.

## Check

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later.
The check compares all four methods against a reference that considers each
camera pair separately on seeds 1 and 2. It also tests all 256 two-frame
input patterns at each of seven positions, cross-byte traps, empty inputs,
widths around 32 bytes and ordered requests mixing all operations.
