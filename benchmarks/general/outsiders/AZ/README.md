# Parts catalog print and index fragments

These workloads use the three-field codebook interface of target AZ. Each
job is a tuple of source bytes, a 256-entry tuple of replacement bytes and
a tuple of half-open byte ranges. Return one complete byte string per range
in request order. Each byte independently expands to its codebook entry.
All requests are available together.

The source is a synthetic catalog of clamps, clips and related parts. Each
entry gives a model heading and a line of dimensional constraints. The
renderer converts literal ampersands and angle brackets to HTML entities
and line feeds to `<br>`. Other bytes pass through unchanged. The fragments
are intended for display as text in a page body.

* **Ordinary.** A print service prepares three layouts of the same catalog,
  with different numbers of entries per page. Pages within a layout omit
  the blank separator at a page break. Layouts overlap across much of the
  catalog because their breaks usually differ.
* **Adverse.** A compact index lists a short heading for every part and
  includes a full preview for about one in eight. Most headings have no
  overlapping request. A selected heading is a prefix of its full preview.

The generator varies the two catalogs independently using one local seeded
generator. Each has 132 to 180 entries. Print order and index order replace
the original examples' shuffled clusters. The transformation here has
variable output widths even for equally sized input ranges.

## Specialist

`special` inspects the supplied codebook inside every call. For up to eight
changed byte values it tries to order literal byte replacements. A pass can
run once all other symbols it emits have already had their turns. For
example, replacing ampersands first preserves the ampersands that the angle
bracket passes introduce. Replacing line feeds last preserves the brackets
in the inserted tags. A single replacement pass never reprocesses its own
output. By induction each original byte expands exactly once.

If the dependencies form a cycle or more than eight values change, the
specialist uses direct codebook lookup and concatenation. The cutoff bounds
the number of passes. Each pass scans a requested fragment and may allocate
intermediate bytes. Repeated ranges pay that cost again. Grouping overlaps
can instead share the expansion, at the cost of planning and tracking
variable-length offsets. Both approaches must deliver the full output.

Run `python3 -B check.py /path/to/trial.py` to compare all four methods on
both seeds, empty and repeated ranges, and additional codebooks with
deletions, chained substitutions and cycles.
