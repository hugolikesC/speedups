# Checking snapshot JSON byte for byte

`audit.py` checks an encoder through its public interface. It uses only the Python 3.10+ standard library and synthetic inputs. Pass a zero-argument factory that returns an object with `encode(table, values)`.

```python
from audit import exercise

checked = exercise(make)
```

A successful call returns 4,840. A failed request raises `AssertionError` with the stream and zero-based request index. Byte mismatches include the first differing offset and short excerpts. Exceptions from the encoder are chained to the diagnostic.

## Expected output

A snapshot maps names to integer version IDs. Each referenced ID has a JSON payload in `values`. Before calling the encoder, the audit sorts the original names in Python string order and dumps the list of `[name, payload]` pairs. It uses ASCII escapes, compact separators, the original order of keys inside payloads and one final LF. It compares bytes directly, including the empty result `b"[]\n"`.

For example, `"\ud800\udc00"` and `"\U00010000"` are distinct Python names with identical ASCII JSON spellings. The name `"\ue000"` sorts between them. Sorting escaped names or parsing the result back into objects can lose this distinction.

## Coverage

| Stream | Calls | Checks |
| --- | ---: | --- |
| `payloads` | 24 | Empty inputs, extra IDs, shared lists, 32 levels of nesting, integer extremes, reordered dictionaries and booleans versus integers |
| `unicode` | 10 | Lone surrogates, control characters, combining marks, identical escapes and names with numeric text |
| `left` and `right` | 10 | Two live encoders use the same table and ID with different payloads |
| `recycle` | 519 | The caller edits both outer dictionaries between calls, renames entries and brings back old versions |
| `ranges` | 162 | Row counts around powers of two, reversals, version rotations and edits at the start, middle and end |
| `lengths` | 18 | Outputs just below, at and just above 256, 4,096 and 65,536 bytes, followed by a last-row change |
| `transitions` | 4,097 | Every ordered transition among 64 small tables, including unchanged tables |

In the last stream, each of three names can be absent or use one of three distinct version IDs with equal integer hashes. Each of the 4,096 directed transitions occurs exactly once. Within every stream a reused ID keeps its serialized value, even across removals. The integer limit on payloads does not restrict version IDs.

## Self-test and limits

```sh
python3 -B check.py
```

The self-test uses a separate JSON writer, checks version histories and transition coverage, and verifies rejection of 17 deliberate faults. These include delayed input mutation, stale answers after edits and an extra LF on call 4,000.

The audit records caller-owned container order and references, checks for changes after calls and keeps every output for a final comparison. Its own memory grows with the test history. It cannot detect every transient write that was undone before inspection, prove a bound on private cache size or measure speed.
