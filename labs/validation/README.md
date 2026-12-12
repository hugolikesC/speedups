# Exact JSON validation for recurring local data

The [calendar transfer test](TRANSFER.md) compares this validator, direct decoding, two caches and a new rolling method on complete schedules with insertions, edits and invalid records. A [follow-up test](HYBRID.md) combines event reuse and rolling checks.

A [test on ten additional histories](NEXT.md) reverses the two caches with the same twelve calendars in a different order. It includes cold runs, dense changes and misses near the capacity limit.

Validate UTF-8 rows, inventory snapshots and sliding arrays using Python 3.10 or newer and its standard library. Identical rows reuse a boolean verdict. For distinct snapshots, the validator can check the changed fields and compare the rest exactly. A separate streaming guard can stop an invalid record before it finishes arriving.

See the [measured results](SUMMARY.md) and [correctness argument](CORRECTNESS.md). The API returns decisions. It does not return decoded objects. It supports a deliberately small schema language.

## Try the command line

Run these commands in this directory.

~~~sh
python3 -B check.py
python3 -B rows.py stock.schema.json stock.ndjson
python3 -B rows.py stock.schema.json stock.ndjson --mode keep
python3 -B rows.py stock.schema.json stock.ndjson --mode summary
python3 -B bench.py
~~~

The [example file](stock.ndjson) gives five decisions, in order, of true, true, false, true and false. The negative count and duplicate key are invalid. An integral decimal such as 2.0 is a valid integer.

Omit the input filename to read standard input. A record is one line with its terminating LF removed. A preceding CR counts toward the byte limit and is permitted JSON whitespace. An empty line is invalid. A final record without LF is checked normally. Oversized lines produce one invalid result and are drained in bounded chunks. The default output has one boolean per line. `--mode keep` copies each accepted row with an LF terminator. `--mode summary` reports counts and reuse statistics. Try `--cache-bytes 0` for a stream of unrelated records or `--no-layout` for exact row caching alone.

## Use the library

From the parent directory, import the package and build a validator once per schema.

~~~python
from validation import Validator

stock = Validator({
    "type": "object",
    "properties": {
        "sku": {"type": "string", "minLength": 1},
        "count": {"type": "integer", "minimum": 0},
    },
    "required": ["sku", "count"],
    "additionalProperties": False,
})

assert stock.validate(b'{"sku":"nut","count":12}')
assert not stock.validate(b'{"sku":"nut","count":true}')

record = stock.stream(horizon=64)
assert record.feed(b'{"sku":"nut","cou')
assert record.feed(b'nt":12}')
assert record.finish()
print(stock.info())
stock.clear()
~~~

Use immutable `bytes`. The constructor takes its own schema snapshot. A shared validator serializes cache and decoder access with a lock. Give each concurrently arriving document a separate stream. A false feed is permanent. A true feed is provisional, even if the text appears complete. `finish()` is idempotent and the only way to accept a stream. Further feeds after finishing raise `RuntimeError`.

The default `stream()` runs all prefix checks. `stream(horizon=64)` inspects just the first 64 bytes for irreversible errors and defers the rest to the final decision. The horizon may split a multibyte character, escape or number. `stream(early=False)` only buffers and enforces the byte cap before finishing. Prefer `validate()` for complete rows already in memory. Prefix checking is especially useful when a record has a discriminating field near its start and the remaining chunks can be discarded.

## Supported input

Each schema node is a dictionary with a single `type`. All object property names are strings. Unsupported types and keywords raise `ValueError` at construction.

| Type | Optional fields |
|---|---|
| `object` | `properties` mapping names to schemas, `required` list of distinct names, boolean `additionalProperties` defaulting to true |
| `array` | One `items` schema for all elements, `minItems`, `maxItems` |
| `string` | `minLength`, `maxLength`, counting decoded Unicode code points |
| `integer`, `number` | Inclusive `minimum`, `maximum` |
| `boolean`, `null` | No type-specific fields |

Every node also permits scalar `const` and a nonempty list of scalar `enum` values. Both apply if supplied. A container cannot equal a scalar. Length and count bounds are nonnegative Python integers. Finite schema floats are interpreted through their shortest decimal spelling. Use Python integers or `Decimal` to specify exact large bounds.

A document contains one JSON value. The profile rejects a BOM, invalid UTF-8, duplicate decoded property names, unpaired surrogate escapes and nonfinite constants. It accepts at most 64 nested containers and at most 256 characters per numeric token, with explicit exponent magnitude at most 10,000. Integers are mathematical integers, so `1.00` and `10e-1` qualify. Booleans are distinct from numbers. Strings are compared exactly without Unicode normalization. The same limits apply to fields allowed by an open object schema. Schemas are trusted configuration. There is no support for arbitrary references, regular expression keywords, cross-field checks or unique array items.

## Reuse policy and memory

* `max_bytes` defaults to 1 MiB per input, including whitespace. Each live stream buffers up to that amount and may also hold parser state for unfinished keys and containers.
* `cache_bytes` defaults to 1 MiB of retained whole-row payload, with at most `max_entries=1024`. The most recently used row is compared by bytes before hashing. Other rows use an exact least-recently-used dictionary. Both positive and negative verdicts can be reused.
* `use_layout=True` permits one learned layout. Two similar, fully checked rows of at least 768 bytes can trigger learning. Up to 2,048 disjoint values are indexed. Unchanged groups compare directly. Frequently stable regions can be merged into longer literals. More than 12 changed slots trigger a retry. A separate top-level array path can reuse a verified suffix after a slide of up to 16 elements and at most half the array.
* `layout_bytes` defaults to 512 KiB, capped by `cache_bytes`. This is a separate budget measured in equivalent UTF-8 source bytes for retained fragments, groups, specialized literals and a possible sliding reference. Sampling uses at most four additional 64-byte fragments. These limits exclude Python object overhead, internal Unicode storage, temporary decoded objects, schema storage and stream buffers. They are not a process memory cap.
* Use `cache_bytes=0` or `max_entries=0` to disable all reuse. `clear()` drops stored rows, suggestions, layouts and counters. These caches retain input data in process memory until evicted or cleared.

A plan is only an acceleration opportunity. If any required comparison fails, the ordinary parser can still accept a different valid structure. The [proof notes](CORRECTNESS.md) cover separators, complete token boundaries, recursive depth, translated array positions and safe early rejection.

## Verify and measure

~~~sh
python3 -B check.py --sweep
python3 -B bench.py --suite all --rounds 5 --csv
python3 -B bench.py --suite forward --rounds 5 --csv
python3 -B bench.py --suite setup --rounds 5 --csv
python3 -B bench.py --suite stream --rounds 5 --csv
~~~

The suites use deterministic synthetic local rows. The [differential oracle](differential.py) walks a fully parsed tree independently. [Adversarial tests](adversarial.py) change structure, delimiters, slot widths, nested keys, number spellings and array overlap. [Prefix tests](test_prefix.py) exercise split characters and incomplete tokens. The extended check also tests sliding arrays, interleaved streams, line framing, byte bounds and unusual decimal contexts.

The default timer measures process CPU time. `--timer wall` selects elapsed time. Times exclude fixture construction, file I/O and input buffer preparation. Each method receives new byte buffers on each pass to avoid reusing object identity or a precomputed byte hash. Cold batches include validator construction and every learning decision. Warm batches replay the same rows in the same order on that instance. The starting method rotates between rounds. The reported time for each method is its median across rounds.

| Column | Meaning |
|---|---|
| `loads_ms`, `decoder_ms` | Independent schema-specialized checks with `json.loads` or a reused `JSONDecoder` |
| `memo_ms` | Reused decoder plus `functools.lru_cache`, capped at 1,024 entries and at the number of largest rows fitting 1 MiB |
| `full_ms`, `lru_ms`, `auto_ms` | This implementation with reuse disabled, whole-row reuse only, or default adaptive reuse |
| `speedup`, `vs_memo` | Faster uncached baseline divided by adaptive time, and conventional memoized time divided by adaptive time |
| `hits`, `hot_hits` | Exact hits and the subset served by the most recent row |
| `layout_hits`, `compact_hits`, `window_hits` | Successful layout checks and their specialized-literal and sliding-array subsets |
| `fields_rechecked` | Changed child values decoded for successful layout checks, including newly appended elements |

The forward suite uses 24 distinct 1,024-bin snapshots in each scenario. Its first eight are cold. The following 16 are new rows with the same validator, and are never a replay. The additional `equal_ms` baseline gives the conventional decorator the combined 1.5 MiB source-byte budget. The `vs_equal` column uses that baseline. This equalizes the declared payload allowance, while Python allocations, metadata sizes and actual memory consumption can differ.

Published CSVs contain the [44 ordinary cases](measurements.csv), [disjoint continuation](forward.csv), [setup stages](setup.csv) and [streaming policies](streams.csv). These are example timings. Deterministic verdicts and coverage should reproduce across machines, while times vary.

The stream suite times local chunk delivery and processing until the first definitive rejection or the end. Bytes taken include the chunk containing the error. The setup suite reports microseconds for schema construction, first validation, second validation including learning, and the mean per subsequent row within a trial. For simple one-off rows or nonrecurring layouts the reuse work can cost more than decoding from scratch.
