# When different sources agree on short previews

The evaluator shares work between equal numeric sources or equal tab
layouts. Two sources can still agree for every short request and differ
on their longest result. A cache indexed by source representative and
length then retains one copy of each short tuple per representative.

## Differential checks

Run `python3 -B audit.py trial.py improved.py` with the two reviewed
modules as arguments. The reference processes each request independently.
It advances a tab to the next eight-column stop, cycles the seven daily
changes with daily clipping, and rounds a weighted endpoint sum using
the quotient and remainder. A doubled remainder at least as large as the
span rounds upward, including on negative half ties.

The audit checked the direct method, the submitted evaluator and an
alternative gather against that reference. All 22 batches and 11,424
requests per method matched in value, order and exact tuple and integer
types. The audit checked all 66 saved batches again after later calls.

The tests enumerate all seven-position tab and space layouts and all
prefix lengths for spans one through eight with endpoint heights from
−2 through 2. Tripling both rise and span must preserve every sample
at the original coordinates. This checks the packed and ordinary line
calculations against one another across the packing limit. Inventory
cases cover both drift directions, saturation, partial weeks and large
integers. Other cases exercise zero lengths, repeated requests, sparse
source IDs, equal records with different maximum lengths and both sides
of the gather thresholds.

## Retained output cost

Each of 32 sources receives requests for length 160 and every length
from 49 to 96, giving 1,568 requests. The first three batches have
distinct long answers and a shared first 96 values.

* Text has one tab at position 96 + 2i for source i. Every earlier
  character advances by one. An even tab position guarantees a visible
  difference from an ordinary character.
* Lines rise from zero to one over a span of 2 × (96 + i). The first
  rounded one occurs at index 96 + i.
* Inventory starts at zero, gains one each day and stops at 96 + i.
* A control holds a different constant stock for each source. Even the
  first output values differ.

The counts below sum the lengths of distinct live inner tuple objects
in each returned batch. The minimum counts one tuple per distinct value.
It excludes the common 1,568 outer references, integer objects, temporary
allocations, indexing and computation.

| Batch | Direct | Submitted | Alternative gather | Minimum |
| --- | ---: | ---: | ---: | ---: |
| Late tab | 116,480 | 116,480 | 8,600 | 8,600 |
| Late rounding | 116,480 | 116,480 | 8,600 | 8,600 |
| Late clipping | 116,480 | 116,480 | 8,600 | 8,600 |
| Distinct stock | 116,480 | 116,480 | 116,480 | 116,480 |

The 32 long rows need 5,120 slots. The shorter lengths sum to 3,480.
The submitted gather retains those shorter slots 32 times in each of
the first three batches. More generally, with S distinct longest rows
of length 5S and shared requested lengths from 3S/2 + 1 through 3S for
even S, per-source slicing needs Θ(S³) slots. Sharing equal answers
needs Θ(S²) slots. The submitted method still saves kernel work by
evaluating each longest row once.

## A possible gather step

The demonstration builds one longest row per active ID and sorts these
rows lexicographically. Equal prefixes of any fixed length occupy a
contiguous interval in that order. At each row, keep the slice cache
through the length of its common prefix with the previous row. Clear the
longer slots. Fill a missing slot only on request, and write the answer
to its original request position. A cached prefix remains valid even
across intervening rows that never requested that length. Immutability
makes it safe to return the same tuple to several readers.

This step can follow existing source grouping. It can also help with
forecast scenarios that diverge only after a scheduled change. Sorting
S rows of maximum length L can cost O(S log S) comparisons of up to L
integers each. Checking adjacent rows and resizing the cache cost work
linear in the sum of row lengths. The control shows why a batch with
little overlap can lose. A practical implementation could first compare
the potential shorter-slice volume with the total length of the long
rows and skip grouping when that volume is small. The counts measure
retained tuple positions only and establish no elapsed-time gain.
