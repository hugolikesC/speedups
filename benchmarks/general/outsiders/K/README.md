# Elevation ranges while panning a terrain preview

This application uses the `signal` operation of target K. A terrain editor displays the lowest and highest elevations in each cell relative to a selected reference plane. A cell contains four samples across and two down, stored in row order as eight big-endian signed 16-bit integers in centimetres. Subtract the frame's integer reference height from both extrema. The answer contains a pair for every cell in row order, including duplicates, for every frame in arrival order.

## Two ways to navigate one map

Each seed generates an 80 by 36 cell field with intersecting slopes and small variations in height. Both traces start at the same location and hold the same reference plane. Each contains 12 complete snapshots of a 20 by 12 cell viewport. No coordinates or movement hints accompany the bytes.

* **Ordinary** pans one to three cells to the right per frame and up to one cell vertically. Each visible strip can move in two dimensions while the byte length stays fixed. This differs from editing a few samples in place.
* **Adverse** jumps between 12 separate bookmarked plots. The windows cover disjoint parts of the field. Searching for a previous strip adds work when the map offers no reusable cells.

## Specialist

The control searches the preceding frame for two adjacent cells near the centre of the new view. A record-aligned occurrence suggests a horizontal and vertical displacement. For each row in the proposed overlap, it verifies every byte in the strip at the proposed source position before copying the corresponding answers. Gaps and failed strips are decoded from the current bytes. The cursor advances only past verified strips, so the gaps also include any failed rows in the correct order.

The 20-column geometry guides the search. It cannot establish equality. A repeated landmark may suggest the wrong displacement and lose reuse. Exact byte comparisons and an unchanged reference plane are sufficient because a cell's answer is independent of its position. Changed reference heights, changed sizes, incomplete viewport rows or missing landmarks use direct decoding. Identical snapshots at the same reference height reuse their entire report.

Each call constructs its decoder and retains only the previous frame for matching. Finding the landmark, verifying strips, decoding remaining cells and copying answer references can all take linear work per frame. All replies stay available in the returned tuple.

## Check

Run `python3 -B check.py PATH_TO_TRIAL_PY` after inspecting the target source. The checker reconstructs signed fields independently and compares the types, values and order of all four implementations. It also counts shared cell records between adjacent frames with multiplicity, regardless of position. Seeds 1 and 2 respectively share 2,291 and 2,255 of the 2,640 cells after the initial frame while panning. Neither bookmark trace has an adjacent match. These counts describe the inputs.
