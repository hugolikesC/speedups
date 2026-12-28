# Plotter span export

This application uses target CH's signed 16-bit range check. The operation
tag is `audio`, which selects that numeric check. Here the integers are
horizontal offsets from a plotter's registration origin. Every boundary
must fit the signed field, including the exclusive end of each filled span.

Each occupied scanline contains a nonempty, strictly increasing tuple of
alternating start and end coordinates. The row index supplies its vertical
position. For example, `(-12, -3, 4, 9)` describes two filled spans. The
export is ready when every coordinate lies between −32,768 and 32,767
inclusive. Each edit replaces one complete scanline. The output includes
the initial readiness bit and one boolean after every replacement, even
during a multirow redraw.

## Traffic

- **Ordinary** models a striped stencil with five independently movable
  bands. Each band contains four to seven scanlines with eight to 22 spans
  apiece. Twelve drags preview tentative horizontal positions and settle
  on guides. The editor redraws each band in scanline order as it moves.
  A single translation moves all boundaries on a line together.
- **Adverse** models final touch-ups to a narrow solid strip near the
  right edge of the coordinate range. Each of 256 lines has just one
  span. Twelve separate handles get an extension preview and a final
  adjustment. The large initial collection and brief edits leave little
  opportunity to defer work. Each adjustment ends within range.

The edit patterns model geometry updates and transient overhangs across
neighboring scanlines. Coordinates within a scanline are ordered because
the renderer emits disjoint spans from left to right. No sorting occurs
during export.

## Specialist and limits

The specialist checks only the two endpoints of each scanline. The first
is its minimum and the last is its maximum. A set tracks indices currently
outside the permitted range. Replacing a line can change only its own
membership. With N lines and E edits, the specialist performs N + E
endpoint checks and expected linear bookkeeping, retaining at most N
indices plus E + 1 output booleans.

The endpoint shortcut requires the stated ordering invariant. An unsorted
coordinate stream can hide an overflow in the middle. A renderer accepting
arbitrary spans would need to check every coordinate or establish the
ordering first. The readiness flag covers only field width, with no checks
for shape continuity or other drawing constraints.

Run `python3 -B check.py /path/to/trial.py` with the reviewed target.
The independent reference scans individual coordinates. Checks include
both seeds, empty drawings, exact signed limits, repeated edits and
multiple simultaneous overhangs.
