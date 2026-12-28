# Reusing current rows under a result budget

**Verdict — a useful niche optimization.** The reported rotation survives
an independent implementation of the inputs and a different application.
The extra reuse depends on which answers are still present in live rows.
Selection and delivery of the ordered answer still cost work. A pause in
cache admissions can prevent reuse for an entire burst of identical requests.
All comparisons below count work. There are no elapsed-time estimates.

Run with Python 3.10 or later. The first command exercises the independent
implementations. The second also tests the reviewed methods in a trusted
directory containing `experiment.py`.

```sh
python3 -B independent.py
python3 -B independent.py path/to/reviewed-directory
```

## Application and accounting

A warehouse assigns units to cartons. Each job reads two source integers,
clamping demand to 0–255 and carton capacity to 8–255. This pair completely
determines a 64-byte label sheet. Preparation emits 32 carton counts.
Three stages emit cumulative counts, inclusive unit ranges and a sheet
ordered left to right then right to left on alternate shelves. Empty cartons
receive zero pairs. Each preparation therefore entails three stage calls
and 192 bytes of callback output including preparation. These are boundary
lengths, independent of physical allocations.

A separate oracle places each carton directly in its final slot. It checks
every byte in job order after the initial load and each batch of replacements.
Later writes to an index win. Tests retain all replies, edit every fifth
list and verify both saved and subsequent replies. Other tests include
duplicate jobs, self-pairs, empty batches, oversize results and repeated
source writes. All indexed methods first build two reverse edges per job.
They visit a changed source's outgoing edges, then select once per distinct
touched job in discovery order. A request occurs on initial load or a change
of selected code. Every answer still copies all row references.

## How many calculations were needed?

These are preparations from an empty cache including setup, with K equal
to 17 and an entry limit of 512 bytes. Each indexed direct request runs
one full calculation. LRU columns name result capacities. The reviewed
`current` stores up to 34 row indices. The reviewed `bounded` stores up
to 17 results and 17 links. The last two columns are the alternatives below.

| Input | Direct | LRU 17 | LRU 18 | LRU 34 | Current | Bounded | Split | Flex |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rotation | 192 | 113 | 113 | 34 | 34 | 34 | 34 | 34 |
| Aisles | 474 | 191 | 186 | 33 | 74 | 112 | 42 | 33 |
| Ring | 108 | 108 | 18 | 18 | 108 | 40 | 18 | 18 |
| Burst | 68 | 35 | 35 | 35 | 35 | 68 | 35 | 35 |
| Favorites | 68 | 51 | 51 | 34 | 68 | 34 | 51 | 51 |
| Unique | 102 | 102 | 102 | 102 | 102 | 102 | 102 | 102 |

Rotation relabels the favorable two groups of 17 codes. As reported, 192
index edges, 96 writes and 96 edge visits produce 192 selections across
4,704 output positions. Ring cycles through 18 quantities six times in one
row. Just one more LRU result slot eliminates all repeat calculations there.

The independent **aisles** case has 16 demand series and six shared lane
capacities. Each of 48 updates changes one demand, and every eighth also
changes a lane. From 22 source values and 96 jobs, setup adds 192 edges
and selects 96 codes. The 54 writes cause 384 edge visits, six overlaps
and 378 further selections. All 474 selections issue requests. Every
method emits 4,704 references. Cache costs on this same case follow.

| Policy | Initial preparations | Main probes | Extra probes | Changes | Peak result bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Indexed direct | 96 | 0 | 0 | 0 | 0 |
| LRU 17 | 66 | 474 | 0 | 648 | 1,088 |
| LRU 34 | 33 | 474 | 0 | 474 | 2,112 |
| Current | 33 | 474 | 0 | 915 | 0 |
| Bounded | 41 | 474 | 188 | 772 | 1,088 |
| Split | 33 | 474 | 378 | 954 | 1,088 |
| Flex | 33 | 474 | 378 | 968 | 1,024 |

Extra probes search the link table or check the outgoing row's code in
the shared directory. Current uses its main probe to look up the owner.
Changes count insertions, removals, touches, protected rotations and
in-place conversions once each, including successful removals during a
probe. These are separate operation counts with overlapping work. The
reviewed policies also check stored codes on successful link lookups.
Current reads 400 valid rows and rejects 41 stale ones. Bounded reads 94
and rejects 15. Peak bytes charge result entries, excluding live answers,
saved replies and dictionary overhead. Flex peaks at 33 links and 16 saved
results at different times. Split uses at most 17 of each.

Flex saves 79 preparations and 237 stage calls against bounded, or 15,168
bytes of callback output. Those savings have to pay for 190 more probes
and 196 more directory changes, among other costs. With room for 34
results, ordinary LRU matches its calculations here with less maintenance.
The oracle also illustrates how a specialized implementation could fuse
these particular stages. No comparison here establishes a runtime win
against that implementation.

## A shared directory with a preparation guarantee

Use the same pure, fixed pipeline contract as the reviewed method. A compact
nonnegative integer is the complete input to preparation. All results are
immutable bytes, and the observer cares about content and order. Object
identity, undeclared state, exceptions and side effects are outside the model.

```python
from collections import Counter
from independent import CARTONS, aisle_grid, independent

work = Counter()
answers = list(independent(CARTONS, *aisle_grid(), "flex", 17, 512, work))
assert len(answers) == 49 and work["prepares"] == 33
```

Keep **one** ordered dictionary with at most 2K codes, oldest first. An entry
is a row index or the finished bytes. At most K entries can hold bytes.
`flex` lets unused result slots hold extra indices. The stricter `split`
also caps row indices at K.

1. Remove the requested code if present and take the bytes from its entry
   or the designated current row. Compute on a miss.
2. Before overwriting a designated row, replace its old index with the old
   bytes in place. If all K byte slots are full, first discard oldest entries
   until a byte slot opens or the old index itself disappears.
3. For an eligible result, make room under the 2K tag limit by discarding
   the oldest entry if necessary. Append the requested code, pointing at
   the new row. If `split` already has K row indices, append bytes instead.
   Oversize results still retire the previous owner and get no entry.

Only the row being overwritten can invalidate a live index. Step 2 either
saves its correct value or removes its tag. Step 3 leaves every live index
pointing to the right immutable answer when the row is updated. A pending
row can safely supply its old value because it still has that code. Changing
caller-held lists cannot affect the internal rows.

**Why the bound holds.** Order distinct eligible codes by last request,
oldest first. The directory is always a suffix of that order. Hits move to
the end, changing an index into bytes preserves position, and evictions
only remove a prefix. For a retirement under pressure, imagine replacing
the old index before evicting. There would be K+1 byte entries. Removing
through the first byte entry leaves K of them. The actual loop stops at
exactly that point without exceeding the budget. Appending the requested
eligible code then leaves at least K+1 tags. A tag-limit eviction leaves
2K after insertion. Before any eviction all distinct eligible codes remain.

Thus, if every result fits, both variants contain at least the most recent
K+1 distinct requested codes whenever that many exist. Their preparation
counts lie between those of LRU with 2K and K+1 result slots, inclusive.
With mixed sizes only K recent eligible codes are guaranteed, since an
oversize request can retire a witness without adding a tag. These are
per-request hit implications for the same stream, with oversize values
bypassed by LRU as well. No such ordering follows for policies that favor
older popular codes. One update may discard O(K) tags. Each discarded tag
was previously inserted, so dictionary work is amortized constant per
request under ordinary integer hashing.

## What can go wrong

- **Burst.** Start empty with 2K distinct codes followed by 2K identical
  rows for one new code. The reviewed `bounded` policy pauses admissions
  after the first 2K misses. No row for the new code is indexed during
  that pause, so it prepares 4K times. LRU and the same policy without
  the pause (`retry`) need 2K+1. At K equal to one, quantities 1, 2, 3, 3
  with capacity eight suffice. This challenges the admission rule even
  with immediate repetition.
- **Favorites.** In one row, request K favorite codes twice in order,
  then K distinct one-offs, then the favorites again. For K above one,
  the reviewed second chances protect the whole favorite set. The new
  recency rule forgets enough to miss on every returning favorite.
- **Unique.** On a known stream of distinct eligible codes choose indexed
  direct execution and skip all cache probes. If every row changes every
  frame there may be no reason to build an index either.
- **Mixed sizes.** Set K to one and the limit to two bytes. In one row
  request codes 1, 2, 3, 1 whose result lengths equal the codes. Retiring
  the second row value during the oversize request evicts code 1. Both
  variants prepare four times, while two-slot LRU needs three.

The script checks ring, burst, favorites and unique at six capacities. Separate
callback counters verify reported selections, preparations and stages.
For the new rule it also exhausts all 512 three-edit sequences on two rows
and four codes at two capacities, two size limits and both variants. The
4,096 trials compare each decision against the recency rank of the code.
The mechanisms use familiar LRU, reverse dependencies and immutable sharing.
No novelty or typical-workload claim is intended.
