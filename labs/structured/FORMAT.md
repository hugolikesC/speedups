# Structured JSON frame format, version 1

The logical value is a Python JSON tree. Integers are exact within the host's JSON integer limits. Finite floats retain their binary64 value and sign, including negative zero. Object members have distinct string names and retain insertion order. Arrays retain order. Strings are Unicode scalar sequences with no normalization. The frame has no dependence on a prearranged column dictionary.

The reference serialization of a JSON value is UTF-8 with JSON separators `(',', ':')`, no sorting, no ASCII-only escaping and no nonfinite numbers. The Python API works on values. Parsing and reserializing a source text may change whitespace, escapes and numeric spelling. Parsing a JSON decimal uses Python's float conversion, so underflow and rounding follow that conversion. An integer token `-0` becomes 0, while `-0.0` retains its sign. Represent exact decimals as strings if necessary.

## Framing

A frame occupies the entire byte sequence. All displayed `\n` escapes in a frame marker denote one LF byte. A valid UTF-8 JSON document cannot start with the byte for uppercase S. A JSON string containing a marker starts with a quotation mark, so it is unambiguous.

| Leading bytes | Contents |
|---|---|
| Ordinary JSON | The original JSON value, with no escape or other wrapper |
| `SJ1R\n` | One JSON row packet |
| `SJ1C\n` | One JSON column table |
| `SJ1T\n` | One JSON tree packet or its raw pass-through representation |
| `SJ1Z\n` | One complete zlib stream expanding to one of the preceding four frame types |
| `SJ1I\n` | A directory line and individually addressable column bodies |

The zlib decoder rejects trailing bytes, second members and incomplete streams. An indexed frame and another zlib wrapper cannot occur inside an archive wrapper. All indices below start at zero. Square brackets in the grammar stand for arrays. Tags are literal JSON strings.

## Row packets

The packet is `["rp1", mode, keys, schema, dictionary, rows]`. A key index refers to the ordered array of distinct names `keys`. Every interpretation of a row pairs its cells with the specified ordered names, restoring both field membership and field order.

| Mode | Schema | Each row |
|---|---|---|
| `d` | Empty array | Exactly one cell per key |
| `s` | Array of ordered lists of distinct key indices | A signature index followed by a cell for each key in that signature |
| `o` | A string absent from literal cell values | One cell per key. Omit cells equal to this marker |
| `m` | A list of optional key indices | An integer omission mask followed by present cells in key order. Set bit j omits the key at schema position j |

In modes `o` and `m` every input row must be a subsequence of the chosen key order. The encoder merges those order constraints with a topological sort. Mode `s` also handles inconsistent relative key orders.

The signature list in mode `s` is nonempty with no duplicate signatures. An empty individual signature represents an empty object. Mode `m` uses 1 through 53 distinct optional key indices. The mask is nonnegative and below 2 raised to the number of optional keys, with bit 0 least significant.

A dictionary is either `[]` or `[coded_key_indices, pool_of_strings]`. In coded fields only, an integer indexes a string in the pool. The encoder restricts such fields to strings and nulls. Both lists in a nonempty dictionary are nonempty and have no duplicates. The omission marker cannot be in the pool. Its special meaning applies only to an entire cell. A coded cell may be a string literal, an integer reference or a present null. Booleans never count as integer references. Uncoded integers remain integers and nested cells are literal JSON. The decoder checks row widths, key indices, mask ranges, pool indices and marker rules. See [rowpack.py](rowpack.py).

## Column tables

A column table is `[n, fields]` for n records with identical ordered keys. The empty input uses `[0,{}]`. The object `fields` maps each key, in record order, to one descriptor. All field descriptors represent exactly n values. A value in row i is given below.

| Descriptor | Value at zero-based row i |
|---|---|
| `["v", v0, ...]` | The ith of n literal JSON cells |
| `["=", v]` | The same literal v in all rows |
| `["+", a, d]` | The integer a + d·i |
| `["s", pre, a, d, width, post]` | Concatenate pre, a + d·i in nonnegative decimal padded on the left with zeros to at least width digits, and post |
| `["p", block, v0, ...]` | Use pattern index floor(i / block) modulo pattern length |
| `["r", count0, v0, ...]` | Repeat each value for its positive integer run length. Lengths sum to n |
| `["m", default, i0, v0, ...]` | Use the default except at the listed strictly increasing row indices |
| `["d", pool, digits]` | The ith ASCII digit indexes a literal palette of 1 to 10 values |
| `["b", hex]` | Bit i of the nonnegative hexadecimal integer, read as a boolean. Row 0 is the least significant bit |
| `["t", a, delta1, ...]` | Start at integer a. Add the first i signed integer differences |

Zero padding widths are 1 through 128. A periodic block size lies between 1 and n inclusive and the pattern has 1 through ceil(n / block) values. The last repetition or block may be partial. The bit string contains 1 through ceil(n / 4) lowercase hexadecimal characters, with no bits set past row n−1. Counts, lengths, differences and indices use JSON integers. Booleans are a distinct type. See [columnpack.py](columnpack.py).

The period finder computes the longest proper prefix that is also a suffix. Removing that border length from the sequence length gives the shortest repeating prefix when the last repetition may be truncated. The same search applies after collapsing equal-width blocks. Taking the greatest common divisor of every change position guarantees that each block is constant, including a shorter last block. An ID template is emitted only after checking every generated string against the input.

## Indexed tables

Immediately after `SJ1I\n` comes compact JSON `[n, {name: signed_length, ...}]` followed by LF. No literal LF occurs inside the compact directory. Concatenate the field bodies in directory key order. Each body occupies exactly the absolute value of its nonzero signed length in bytes.

A positive length means a literal compact JSON column descriptor. A negative length means one zlib stream expanding to that descriptor. The encoder tries level 1 for bodies of at least 64 bytes and uses it only when the body plus the signed length takes fewer bytes. This preserves independent addressing of each column. The directory and bodies together must exhaust the frame exactly.

A projection checks the directory and only the selected columns. `check()` on the reader validates all descriptors. The directory contains no summary statistics that need to be trusted by a query. The iterator and queries both use the same descriptors. For example, the sum of an arithmetic sequence is n·a + n·(n−1)·d/2. A periodic tally counts complete periods and then each element's overlap with the final partial period. See [indexed.py](indexed.py).

## Tree packets

The sole reserved top-level object has exactly one key, `"~"`. All other top-level values in a tree frame are literal JSON. The reserved object stores a packed batch under this key, initially of size n = 1. A literal object with just that key is always escaped by packing. Interpret a batch according to the following cases.

| Batch | Decoding rule |
|---|---|
| Primitive | Broadcast the same string, null, boolean or number to n positions |
| Object | Decode every field as a batch of size n and zip the fields into n ordered objects |
| Untagged array | Read its n literal values |
| `["!", values]` | Read the n literal values even if the first is a reserved tag |
| `["@", lengths, p]` | Decode p at the sum of lengths, then split into n arrays. One integer length stands for n equal lengths |
| `["+", first, step]` | Generate n integers in arithmetic progression |
| `["=", table, ids]` | Read n primitive values at the given indices in table |
| `["*", p]` | Decode a single item and supply n copies |
| `["|", tags, p0, ...]` | Decode each group at the number of occurrences of its tag. For each tag consume the next value of that group in order |

Array lengths are nonnegative integers. A repetition requires n > 0. Interleaving uses 2 through n groups and exactly n zero-based integer tags, with every group used. The first element of an array activates a tag only when it is one of the six single-character strings in the table. All data inside literal cells retain their ordinary JSON interpretation. Induct on the packed tree to see that the encoder's column splitting, concatenation, repetition and grouping are inverted by these rules. Reading only a path through the tree skips unrequested sibling fields. See [treepack.py](treepack.py).

## Selection and scope

The auto encoder compares the actual lengths of the plain, column, row and tree frames that apply, in that order. It retains the first shortest frame. The archive encoder additionally considers a level-6 zlib wrapper for each candidate. These are minima over the generated candidates. The table, dictionary and tree heuristics do not solve a global compression problem. The indexed mode is selected explicitly so offsets and independent field access are preserved.

Use trusted data and choose resource limits appropriate to the application. Compressed arrays, integer progressions and repeated objects can describe far more output than the stored bytes. The full-frame convenience decoder assumes sufficient memory for the expanded value. Lower-level table readers accept `max_cells` and tree decoding accepts `max_values`. These are separate logical limits and do not bound compressed byte size, recursion depth or all intermediate allocations.
