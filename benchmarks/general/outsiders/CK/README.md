# Does a vector shape cover an alignment mark?

This application uses the coverage operation from trial CK. A drawing
editor previews a filled shape made of triangles. After each move of a
control point, it reports whether any face covers a fixed alignment mark
at the origin. The output is one Boolean per edit in order, including a
reply for an unchanged position. There is no initial reply.

The geometry uses integer coordinate pairs and fixed, nonempty rings of
point indices. Close each ring and count crossings of the positive
horizontal ray. An edge contributes when exactly one endpoint has positive
height and the intersection lies strictly to the right of the origin.
Odd parity gives coverage. This convention applies even on seams and
vertices. Faces combine by union, so overlapping faces never cancel.

## Workloads

The original geometry uses separate polygons. Here several short faces
share a control point, and consecutive edits trace a drag.

* **Ordinary** models a ribbon with nine cross sections and 16 triangles.
  A designer narrows the strip along one edge, then widens it on the
  return pass. Each handle moves in three or four samples.
* **Adverse** models a pointer with a curved back and 12 triangles sharing
  a movable tip. Four drags carry the tip across the mark. Every face
  depends on this point, so an edit can invalidate any previous witness.

The seed varies the geometry, drag destinations and sample counts.

## Specialist

Build a table of undirected edges indexed from both endpoints. Each edge
stores its current crossing flag and a bit mask of faces that traverse it
an odd number of times. Repeated traversals within one face cancel.
A second mask stores the current parity of every face.

Moving a point can only change crossings on incident edges. Recheck those
edges and toggle the corresponding face bits for each crossing that
changes. A nonzero face mask means at least one face covers the mark.
All indexing and initial parity calculations occur inside each call.

Setup visits every ring edge, and storage includes the points, distinct
edges and their masks. Each actual move costs one crossing test per
incident edge. Large fans increase that cost, and mask operations grow
with the number of machine words needed for the faces. A short edit
session or an easy first witness can favor a direct scan. Changes to
mesh connectivity require a new index.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
The checks compare all four methods with exact rational intersections,
including reversed rings, repeated edges, boundary moves and saved replies.
