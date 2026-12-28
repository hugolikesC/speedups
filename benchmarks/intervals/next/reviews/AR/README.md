# Testing editable label layouts across cache invalidations

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with two
reviewed Python modules. Each engine receives the same operations. The
reference keeps an ordinary list of widths, commits edits in order and
recomputes answers from the current list. Any discrepancy exits with an
error. The script checks the types of nested fields, including the
distinction between a Boolean line break and an integer column. It checks
all saved replies again after releasing the engines. Opaque labels and
preview summaries reject comparison, hashing and truth tests.

## Four deterministic traces

* **Ordinary preview** places labels on lines of 40 columns, skipping
  labels of width zero. Each placement records its original index, width,
  starting column and whether it started a new line. The reference tracks
  free space. The scanner tracks used space. Repeated changes on either
  side of a block boundary shift within their blocks. A later edit in a
  previously stable gap is followed by a disjoint partial query before
  the whole preview. A clear with pending writes tests item retention.
* **Masked changes** searches for the first label at least 30 columns
  wide. The join returns the leftmost matching object. At first, label 0
  hides a change from 31 to 39 at label 36 in a clipped final block.
  Removing the first match must reveal the updated width, even if the
  unchanged first object allowed tree repair to stop early. Later batches
  change just five positions across five of ten blocks. This combines
  dense block invalidation with sparse edits eligible for gap reuse.
* **Cache turnover** cycles through 41 incoming states, repeats labels at
  41 positions and requests 70 distinct partial ranges. It revisits old
  requests and edits a label before checking several whole previews.
* **Long print runs** sum the one-based source indices of labels that
  start new lines. For repetition the reference fills the remaining
  columns, then divides the leftover copies into full lines and a final
  line. It checks counts up to 2^63 − 1 immediately after duplicate edits.
  Each copy retains its source index.

## Observations and limits

Both engines passed 428 calls each, comprising 224 queries, 151 repetitions,
49 replacements and 4 clears. All 750 retained replies across the two
engines matched again. These traces cover valid sequential calls. They
cannot prove general correctness or establish that unused entries are
released. Varying incoming states can require new gap scans even when
the gap contents stay fixed. The test measures neither memory nor runtime.
