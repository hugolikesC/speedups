# Evaluating repeated byte streams from cumulative thresholds

Each call receives an operation, an initial state and the complete byte
stream. It returns the final state, an integer total and all output bytes
in order. A message that exactly fills a frame stays in that open frame.
Every double quote toggles the export mode. Screening carries a residual
from 0 through 254 and emits either 0 or 255 per tone.

The useful shortcut is to express each decision in terms of cumulative
input. For a repeated word, a position in one copy and the same position
in the next have a known difference in cumulative input. This can expose
the decisions before the machine revisits its entering state.

## Finding runs

Repeated-anchor state replay proposes a word from an adjacent match.
The competing periodic-prefix method uses a last occurrence to suggest
the endpoint. This implementation combines those approaches. A 24-byte
anchor proposes a width. A backward search for up to 24 bytes of the
word proposes the last complete copy. Equality of the overlapping spans
one width apart certifies every byte of the repetition by induction.
The comparison uses a view of the input.

An unrelated later match can overestimate the run. On failure, doubling
and bisection recover the local extent. A 96-byte anchor can retry a
failed short proposal. Unsuccessful probes advance 193 bytes and pending
literals are processed together. Local proposals reach 1024 bytes. At
the start, export and screening can also propose a whole-file period up
to half the input length. Frames keep the prefix index bounded. These
choices can miss repetitions. Only verified regions use the shortcut.

## Skipping to the next frame cut

Let P be the sorted cumulative byte totals of one word, including zero,
and M its total. For c copies the available mass is D = cM. With initial
occupancy u, the first full-frame threshold is L = 255 − u. If D is at
most L there is no seal. This covers the all-zero word.

Otherwise take r = L mod M and find the largest prefix p at most r by
binary search. The largest attainable cumulative mass at or below L is
L − r + p, since all complete words add exactly M. The next message
crosses L, so the sealed occupancy is f = 255 − r + p. Record f and
advance L by f. Zero-sized messages cannot change this cut's occupancy.
Each message is at most 255, so every seal advances L by at least one.

The next remainder is (255 + p) mod M. After the initial threshold there
are at most as many possible remainders as word positions. Repeating a
remainder repeats the fills and the distances between thresholds. Copy
the corresponding output for full cycles. For a partial cycle, binary
search the recorded thresholds for the first one at or beyond the target
mass in that cycle. This strict stopping rule keeps exact fills open.
The final occupancy is 255 minus the unused capacity there. Conservation
gives waste as 255 times the number of seals plus final occupancy minus
D and u.

## Rendering a column across copies

For screening, let s = M mod 255. At position i in copy j the entering
residual is (u + P[i] + js) mod 255. A tone t emits white exactly when
the residual is at least 255 − t. The competing flat-band method strides
through a repeated ramp of residues and translates it to binary pixels.
Here each position of a mixed word gets a column of its own. The stride
is the total word increment s, while the threshold depends on t. A
strided assignment places the column directly in chronological order.

Render at most 255 / gcd(s, 255) rows, then repeat complete cycles and
copy the needed prefix. With zero stride one rendered word suffices.
Up to 16 rows use scalar rendering to avoid column setup. Flat bands
share one ramp within the call and use bounded 4096-byte windows. The
quotient and remainder of (u + cM) divided by 255 give the white count
and final residual.

For export the corresponding increment is quote parity modulo two.
The competing complementary-mask method already needs at most two
renderings. With odd parity, exactly one copy in each pair converts
each comma. Splitting once and retaining the original fields allows
both masks. A document without quotes or without commas needs no run
discovery. There is no additional asymptotic gain for this operation.

## Work and counterexamples

Run `check.py` with the original module and competing module as its two
arguments. It compares full replies and exact types with a scalar
interpreter on both visible seeds, boundaries, interrupted repeats,
misleading anchors and the following examples.

* A 31-byte word contains a two followed by thirty ones. Starting at 32
  with 494 copies, word-boundary replay reaches its first repeat after
  247 words or 7657 message visits. The threshold method builds 32 prefix
  entries, visits 31 cut phases and searches once for the tail.
* A tile of tones 0 through 63 followed by 1 has period 255 in residual
  state. Across 96 copies, the periodic-prefix method renders 6240 scalar
  pixels. The column method translates 65 columns of 96 pixels. It still
  writes all 6240 pixels.
* A 1536-byte tile with zero residual increment repeats eight times.
  A unique 128-byte header hides the period from local probes. Screening
  then processes 12416 scalar bytes. Fixed-chunk memoization processes
  13 distinct 128-byte chunks or 1664 scalar bytes, plus cache work.

These counts describe different operations. Building indexes, dictionary
lookups, division, searches, ramp construction, temporary columns and
output assembly all cost work. A dense sequence of large messages can
make a binary search per seal expensive. Frequent short bands copy window
suffixes repeatedly. A cold irregular job can pay for discovery and still
execute every scalar step.

For N input bytes, backward search allowances sum to at most 3N bytes.
The local probes have fixed bounds. Successful extensions and bisections
inspect a geometric sum of lengths proportional to the accepted region.
For word width w the frame index takes O(w) space and at most w + 1
distinct cut searches of O(log(w + 1)) each. With bounded frame widths,
fixed numeric ranges and ordinary dictionary costs, full calls take O(N)
work and O(N) space including the output. Even on an all-zero frame job
an unread message could alter the final occupancy.

The column calculation also applies to a meter issuing one notification
per thousand accumulated units. Given a repeated daily schedule of
increments below a thousand, each time slot has a predictable sequence
of residuals across days. A notification that changes future increments
would invalidate that derivation. These shortcuts require knowledge of
the state transition and the output rule.
