# When an empty batch triggers half a million characters of work

The proposed method chooses eager catalog conversion when the number of
records is at most twice the number of batches. This bounds the number of
speculative conversions. It leaves their cost in characters unbounded.
The same rule can also skip a cheap proof that all requests have one answer.

## Two changes that preserve existing answers

Consider a notification service with 64 templates. The first template says
`OK`. Each other template has a two-digit label and two shared 4,096-character
fragments. Each of 31 batches requests the first template once. Appending
one empty batch changes the conversion policy. The sparse case joins only
the requested template. The eager case holds all 63 unused messages while
building replies. Each has 8,196 characters including the spaces, for
516,348 unused characters. This count follows from the conversion loop and
record lengths. The answers still have just 31 nonempty positions.

The fragments can be shared by reference in the input. With B batches and
fragment length M, an input using O(B + M) space can therefore require
Θ(BM) temporary text in the eager table, even if every actual request
selects one short message. Removing empty batches from the decision would
address this example only. Adding a singleton request for the same short
message can trigger the same change.

For the opposite case, 64 records spell `Track 1` in one or two fragments.
Each of 32 batches cycles through the IDs for 1,024 positions with a
different starting offset. Add one unused record with that same answer.
The algorithm now skips its catalog equality proof. Every row has a
different second ID, so each occupies its own representative slot and
triggers a gather. The entire required answer is unchanged.

| Input | Direct | Submitted | Bounded proof |
| --- | ---: | ---: | ---: |
| 31 singleton batches | 31 | 31 | 31 |
| One empty batch added | 31 | 31 | 31 |
| 64 equivalent templates | 32,768 | 1,024 | 1,024 |
| One equivalent record added | 32,768 | 32,768 | 1,024 |

The table counts positions once per distinct live inner tuple in each
returned answer. It excludes the outer tuple, conversion work, comparisons
and temporary storage. No timings were taken.

## Bounding speculative work

The notice demonstration in `audit.py` sums the distinct row widths to get
a budget W. Even completely interchangeable answers require a tuple of
each requested width. The proof charges one unit per record, one per
fragment and one per ASCII character. It checks the record count before
visiting records and each fragment count before reading lengths. Only
messages that fit the remaining budget are joined. Each is compared with
the first, so there is no table of unused messages.

If every result agrees, valid IDs and immutable results make width alone
sufficient. The 65 short records cost 585 units against a budget of 1,024.
The singleton example has budget one, which rules out even a scan of 64
records. On a difference or an exhausted budget, the demonstration
converts requested IDs on demand. This keeps the speculative phase within
O(B + W) expected work including width discovery. It can join some messages
twice, and it can decline a useful proof when many narrow batches repeat.
Its fallback omits template caching to isolate the decision. The same
budget could precede the submitted representative cache.

A report generator expanding shared text fragments into column headings
faces the same tradeoff. The cost estimate must reflect the conversion.
Counting fragments and bytes suits plain ASCII joins. Formatting arbitrary
objects or performing large integer sums needs a different estimate.

## Correctness checks

Pass `trial.py` and `improved.py` to `audit.py` in that order with Python
3.10 or later. The independent reference adds weights individually, renders
each hexadecimal digit and inserts spaces one by one. It checks the direct
and submitted answers on all 3,097 inputs and the bounded variant on every
notice input. All ordered values, tuple shapes, scalar types and retained
answers agreed.

The 3,072 history cases exhaust ordered pairs of five-position binary rows
with the same second ID. Each pair is embedded in a sequence containing
reused objects, a fresh equal tuple, changed widths, a singleton and an
empty row. Both catalog policies run on all three conversions. A further
21 cases exercise empty catalogs, changed values, large integers, empty
fragments, control characters and interrupted proofs. The four inputs
above also check that adding an empty row or an unused record preserves
the previous answers. These checks cover selected histories and give no
general correctness guarantee.
