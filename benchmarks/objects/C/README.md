# Reuse in ordered JSON objects

Run `python3 -B -bb check.py` on Python 3.10+. The independent checks serialize whole dictionaries, compare one-field fragments, and group matches by displacement. No C extension or workload files are needed.

```python
from analysis import describe

rows = [{"k": True, "x": "é"}, {"k": 1, "x": "é"}, {"k": True, "x": "é"}]
s = describe(rows)
assert s["wire_bytes"] == 54
assert s["changed_literals"] == s["equal_but_changed"] == 2
assert s["changed_literal_bytes"] == 5
assert s["adjacent_repeats"] == 0 and s["repeated_documents"] == 1
```

`describe(frames)` returns a flat dictionary of integers. Each frame is an ordinary flat dictionary in insertion order. Keys are plain strings. Values are strings, signed 64-bit integers, booleans or `None`. Strings must contain valid Unicode scalars. Literal comparisons use compact UTF-8 JSON bytes, with standard escaping and no sorting or normalization. Thus `True` and `1` differ even though Python compares them equal.

## Reading the counts

* `frames`, `transitions`, `empty_frames`, `fields` and the first, minimum and maximum field counts describe the stream. `references` counts two input references per field. Type counts separate booleans and integers. Non-ASCII and escaped counts refer to occurrences of keys or strings, counting each occurrence once per category.
* Compare names between adjacent snapshots. `common_keys`, `added_keys` and `removed_keys` exclude the first frame. `moved_keys` counts common names at different ordinals. `same_key_refs`, `same_value_refs` and `same_pair_refs` check object identity for matching names, including moves. Identity counts depend on how records were allocated.
* `layout_resets` partitions into `schema_resets` when membership changes and `order_resets` when membership stays fixed but order changes. Values may change too. `pure_reorders` require equal literals. `survivor_reorders` includes changes in the relative order of retained names even during membership changes.
* `changed_literals` counts different value bytes for common names. `type_changes` includes `bool_int_changes`. The narrower `equal_but_changed` catches Python equality masking a wire change.
* Rates use integer parts per million, rounded down with zero for an empty denominator. `changed_common_ppm` uses common names. `fresh_fields_ppm` uses all fields and counts first-frame fields, additions and changed literals. `position_changed_ppm` uses fields after the first frame and requires the entire field at the same ordinal to match for reuse.

## Byte costs

`wire_bytes` includes every complete reply and equals `key_bytes + literal_bytes + syntax_bytes`. Quotes belong to keys or literals. Braces, colons and commas are syntax. `changed_literal_bytes` charges the full new literal whenever a retained key's value changes.

The following counts model how many value bytes would need encoding. They overlap and do not measure elapsed time.

| Count | What can be reused from the previous record |
| --- | --- |
| `fresh_literal_bytes` | Equal values by name, including moves. This sums `first_literal_bytes`, `added_literal_bytes` and `changed_literal_bytes`. |
| `positional_literal_bytes` | Equal fields at the same ordinal. |
| `layout_literal_bytes` | Equal fields only when the entire ordered label sequence survives. |

The `fixed_` and `shifted_` counters describe maximal runs of identical fields consecutive in both records. Displacement in field positions is respectively zero or nonzero. A singleton counts as one run. Run bytes include each key, colon and literal plus only internal commas. Earlier edits can change byte offsets even for fixed positions.

`adjacent_repeats` counts exact repeats of the preceding document. `repeated_documents` counts any previously seen document, including adjacent repeats. The corresponding byte totals include entire replies and overlap field reuse. For plain lists and tuples, a 16-bit hash bucket locates a possible earlier match. Only exact byte equality counts. Collisions can require rescans with quadratic worst-case cost. For iterators the index keeps up to 256 distinct documents and 4 MiB of wire data. Beyond that budget, `history_complete == 0` flags lower bounds for the two historical repeat counts. Adjacent metrics remain exact even when an iterator repeatedly mutates one dictionary.
