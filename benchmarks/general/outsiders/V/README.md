# Ink masks for print calibration charts

These workloads use the `light` operation from target V for a directional
ink detector. A byte measures ink coverage, with higher values indicating
darker print. Each snapshot is one complete raster line. The detector
starts off at the left edge of every line. Values of 168 or more turn
it on, values below 88 turn it off, and intermediate values preserve
the previous decision. Each output byte is the decision after that pixel,
either 0 or 1. The detector uses no information from the line above.

Both jobs contain 32 lines of 384 pixels. They represent successive rows
of an image. Differences can occur at many separated positions in a row,
unlike localized revisions to a single series of readings.

- **Ordinary** renders twelve registration marks with different heights,
  widths, slopes and tones. Edge coverage is rounded from eighths of a
  pixel. Adjacent rows can share interiors even when several edges move.
- **Adverse** models a scanned halftone gradient. The chance of a printed
  dot rises from 10 to 90 percent across the sheet. Dot tones vary, and a
  three-sample horizontal blur gives the center sample twice the weight
  of either neighbor. Independent dot placement can change most of a line.

## Specialist

The specialist accepts arbitrary byte strings for this two-threshold
operation, including empty and unequal lengths. It translates the three
input classes to 0, 254 and 255. It packs a line into a little-endian
integer and adds an integer with 1 in every byte. Before the incoming
carry, the three possible sums are 1, 255 and 256. The first clears the
carry, the second propagates it and the third sets it. The outgoing carry
therefore equals the detector state.

XOR of the operands and the sum gives each incoming carry in the low bit
of its byte. Shifting by eight bits and masking places each outgoing
carry at its own pixel. Python integer arithmetic retains the final carry.
The table, width mask, temporary integers and output all belong to the
current call.

The specialist processes each entire line, even an unchanged one. Packing
and unpacking require linear work and temporary storage in the line width.
The arithmetic relies on this particular binary state transition. The
directional detector can extend a mark through a gray region, and it does
not model vertical connectivity or provide a general segmentation method.

Run `python3 -B check.py /path/to/trial.py` with the reviewed file from
target V. Checks compare all output bytes and types with a scalar detector
on seeds 1 and 2 and on boundary and propagation cases.
