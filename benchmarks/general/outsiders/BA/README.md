# Can a source image fill each frame?

This application uses target BA's `kits` operation for image export
preflight. An editor has a folder of source images and a list of output
frames. The result indicates which frames each image can fill by cropping
and downscaling. Only synthetic pixel dimensions are involved.

A record holds the available width and height. A check requires at least
a specified number of pixels along axis 0 or 1. Each generated rule requires
both dimensions of one frame. Rule order follows the export list, and each
source produces one byte per rule, 1 for a fit and 0 otherwise. For example,
a 1200 by 800 image can fill a 900 by 600 frame but fails a 600 by 900 frame.
Orientation is fixed. Cropping is unrestricted, with no padding, rotation
or enlargement. Passing says nothing about composition or image quality.

## Two jobs

* The ordinary job checks 64 images against 48 web exports. Four aspect
  ratios, six container widths and two pixel densities define the output
  sizes. The design uses a common horizontal inset on each side. Source
  sizes include landscape, portrait and square images with small edge trims.
* A collage proof has 4 to 7 candidate images and 18 to 24 independently
  sized frames. With few sources and little repetition of exact thresholds,
  there is less opportunity to recover the cost of preparing an index.

Here many different thresholds constrain just two quantities. A width of
900 satisfies every width requirement up to 900. This ordering also links
checks that share no exact threshold. A stock list with many unrelated
part types offers a different pattern of dependencies.

## Specialist

The specialist derives the largest width and height required by each rule.
Missing bounds default to zero. For fewer than eight sources it compares
dimensions directly. This cutoff is a heuristic.

For a larger job it sorts the distinct thresholds on each axis and builds
a cumulative mask for every threshold. The low bit of each output byte
represents a rule. Two binary searches find the masks for the largest
thresholds each source meets. Intersecting them gives all matching frames.
Equalities count as fits and duplicate frames retain separate bytes.

All setup is local to the call. With R rules and D distinct thresholds on
an axis, sorting costs O(D log D) comparisons and the prefix table uses
O(DR) bits plus index storage. Each source still needs R output bytes. Distinct
dimensions throughout a large catalog can therefore make the table
expensive. The specialist assumes exactly two nonnegative dimensions.
It does not handle arbitrary inventories or other operation codes.

Run `python3 -B check.py path/to/trial.py` using the reviewed BA file.
The checks compare complete ordered byte strings with an independent scan
on both seeds and exercise empty, repeated and boundary requirements.
