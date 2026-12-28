# Work behind an edited byte stream

`analysis.py` provides two offline diagnostics for Python 3.10+. Both return flat dictionaries of integer counts. Run `python3 -B -bb check.py` to verify the geometry and callback accounting with only the standard library.

```python
from operator import add
from analysis import account, describe

class Rescan:
    def __init__(self, initial, scan, merge):
        self.doc, self.scan = initial, scan

    def value(self):
        return self.scan(self.doc)

    def replace(self, start, stop, data):
        self.doc = self.doc[:start] + data + self.doc[stop:]
        return self.value()

edits = [(0, 4, b"aaa"), (0, 3, b"aba"), (0, 3, b"aba"),
         (2, 2, b""), (1, 2, b"bxb")]
sample = (b"aaaa", len, add, edits)
shape = describe(sample)
work = account(Rescan, sample)
assert shape["no_op_edits"] == 2
assert shape["changed_width_bytes"] == 4
assert shape["whole_rescan_bytes"] == work["scanned_bytes"] == 21
assert work["setup_scanned_bytes"] == 4 and work["edit_scanned_bytes"] == 17
```

Each sample is `(initial, scan, merge, edits)`. An edit replaces the half-open byte range `[start, stop)` in the current document. Use valid offsets and plain bytes. The callbacks must describe a deterministic associative summary, with the empty scan as identity and merge in left-to-right order.

## Stream shape

`describe(sample)` applies the edits to a private bytearray. It never calls either callback.

* `whole_rescan_bytes` sums the initial length and every updated length, including no-ops. `no_op_rescan_bytes` is the portion due to no-ops. The extrema and `empty_documents` include the initial document.
* `empty_edits`, `insertions`, `deletions` and `replacements` partition edits by whether the removed and inserted spans are empty. Replacements have two nonempty spans. `no_op_edits` covers empty edits and identical rewrites. Front and end counts overlap for `whole_edits`, including edits on an empty document.
* `removed_bytes` and `inserted_bytes` count the complete submitted spans. Untouched prefix and suffix counts cover the outside bytes. `shifted_suffix_bytes` counts suffix bytes whose offsets change on a resize. An engine may avoid physically copying them.
* Trim the longest equal prefix of the removed and inserted spans, then the longest equal suffix without overlap. This prefix-first rule fixes the location in repetitive content. `changed_old_bytes` and `changed_new_bytes` sum the remaining lengths on either side. `changed_width_bytes` sums their per-edit maxima. Equal interior bytes still count. This measures one contiguous replacement.

## Locality

`raw_` compares consecutive submitted edits. `effective_` uses trimmed spans and skips no-ops. Compare the previous output span with the current input span, both in the document between edits. An insertion has a point as input and a deletion has a point as output.

`gap_bytes` sums the distances between spans, zero for contact or overlap. `touching_pairs` counts all zero gaps. `overlap_pairs` requires at least one shared byte, counted in `overlap_bytes`. `start_travel_bytes` sums absolute differences of start offsets. Each family also reports `pairs` and `max_gap_bytes`.

## Callback work

`account(make, sample)` creates fresh unhashable forwarding objects. It calls the factory once, `value()` once, then `replace` once per submitted edit. Replies stay alive through engine release. The diagnostic never interprets a summary or performs a verification scan.

| Prefix | Scope |
| --- | --- |
| `make_` | Construction |
| `value_` | Initial answer |
| `setup_` | Construction and initial answer |
| `edit_` | All submitted edits, including no-ops |
| No prefix | Entire run |

Each scope reports `scan_calls`, `scanned_bytes`, `empty_scan_calls`, `largest_scan_bytes` for one call, and `merge_calls`. The `peak_edit_` counts give the maximum calls or total scanned bytes in any single edit. An empty scan still counts as a scan. An edit with no callback can still do independent work.

Shape analysis uses space proportional to the peak document length. Edge matching uses a logarithmic number of probes over byte views and linear work in the shorter span in the worst case. Repeated size changes near the front can move long suffixes and produce quadratic total work. Accounting adds constant work per callback and edit, plus storage for every returned summary reference as required by the stream. It measures only calls through the wrappers, so counts alone establish neither result correctness nor a speedup.
