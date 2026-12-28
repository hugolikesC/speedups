# Process a column of bytes with one Python integer

A queue of independent records often has the same small calculation at every
position. Here a byte column carries one field across the queue. A unary stage
uses a 256-entry translation table. Its result can encode a decision shared
by many records, such as whether to use the foreground. The next stages use
bitwise operations or bounded addition on whole columns packed into Python
integers. Every position keeps its own answer, including repetitions.
The sharing happens at individual stages. Four calendars can use the same
table of consecutive openings even when every full record is different.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare full
answers with an independent row evaluator, change block order, test lengths
around the packing threshold and enumerate the two-slot meeting conditions
at all seven start positions.

```python
from trial import optimized

# Three pixels. An opacity of 128 qualifies.
image = ("stencil", 128, (b"abc", b"XYZ", bytes([0, 128, 255])))
assert optimized((image,)) == (b"aYZ",)
wide = ("stencil", 128, tuple(col * 12 for col in image[2]))
assert optimized((wide,)) == (b"aYZ" * 12,)
```

## Input and output

Pass a tuple of blocks to `direct`, `strong` or `optimized`. A block is
`(operation, settings, columns)` with equal-length bytes columns in a tuple.
The answer is a tuple of bytes objects in block order. Each output byte
corresponds to the same position in all input columns. Inputs are complete
snapshots. There is no dependence on later blocks or other calls.

| Operation | Columns | Settings and result |
| --- | --- | --- |
| `stencil` | Background, foreground, opacity | An integer cutoff from 0 through 256. Select foreground at or above the cutoff. |
| `rate` | Weight units, distance units, service ID | `(base, step, zone, fees)`. Add base, completed weight steps, the zone charge per 32 distance units and the selected service fee. |
| `meeting` | Three hosts, then room | `None`. Bits describe eight half hours, earliest first from bit zero. Mark each hour that the room and at least two of the same hosts can attend in full. |
| `switches` | Previous and current switch banks | `None`. Each set output bit identifies a changed switch. |

Rates are nonnegative integers with a positive step. The fee tuple has
1 to 256 entries and IDs must index it. Require
`base + 255 // step + 7 * zone + max(fees) <= 255`. All methods assume
valid inputs.

## Methods and costs

`direct` computes the task in one row loop. `strong` builds the same unary
tables as the packed implementation. For a stencil it copies long runs by
slice and uses a fused selection loop for frequent transitions. It adds
translated fees with built-in maps, combines host availability with a
single comprehension and skips unchanged switch banks after an equality
check.

`optimized` delegates blocks shorter than 32 bytes to the strong method.
For larger blocks it applies the same rule across tasks. For a column of
length n, pack byte i at bit 8i. Corresponding bits stay aligned through
AND, OR and XOR. Each addition stays below 256 per lane by the rate bound,
so no carry can enter a neighbor. Compute neighboring half-hour pairs in a
single-byte lookup before packing. That prevents cross-day shifts. Extract
exactly n little-endian bytes, preserving high zero bytes.

| Per large block | Translated columns | Packed inputs | Whole-integer operations | Output unpackings |
| --- | ---: | ---: | ---: | ---: |
| Stencil | 1 | 3 | 3 | 1 |
| Rates | 3 | 3 | 2 | 1 |
| Meeting | 4 | 4 | 5 | 1 |
| Switches | 0 | 2 | 1 | 1 |

All methods start cold. The packed path builds its tables, translates and
packs columns, evaluates the expression and materializes every output.
Integer operations still process a number of digits proportional to block
length. Scratch space scales with the largest block for these fixed
expressions. Storing the ordered replies costs one byte per position plus
containers. The inputs already use a column layout. A caller starting from
separate row objects would also have to gather the columns.

`cases(seed)` generates a 3,072-pixel poster patch, 2,560 parcel quotes,
2,016 room-day schedules and 96 short switch updates. Periodic switch
refreshes often leave everything unchanged. The strong method can then
return zeros without packing, even on banks above the cutoff. Uniform
stencils also favor simple selection. The cutoff is a heuristic. Packing
requires lane-independent operators and a proof that arithmetic cannot
overflow. Arbitrary Python callbacks, carries and cross-record dependencies
need different treatment.
