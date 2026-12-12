# Can a checked writer beat a specialist?

An industrial display publishes the same nine fields again and again. A larger dashboard refreshes hundreds of readings. Both need a complete JSON document on every update. If all we know is the list of labels and the current tuple of values, can we beat someone who knows exactly what the display can show?

Eleven teams each supplied two applications and their own fast writer. We froze the [general methods](sources.json) before opening their code. Running two seeds per scenario gave 44 streams, 5,741 documents and 23,332,022 bytes per pass. We kept every reply until timing stopped and compared it byte for byte with a separate full serialization. Each stream used a new writer. The clock covered sorting the names, preparing the writer, producing the first and all subsequent answers and releasing the writer. The native module was already loaded.

## A stronger opponent changes the answer

On CPython 3.13.18, sorting and serializing complete rows with the general Whole writer took 113.32 ms in total. Keeping the previous whole reply for identical inputs reduced this to 98.26 ms. The checked Python package took 65.86 ms. Yet the specialized writers needed just 17.83 ms. All 44 were faster than either checked Python implementation. A comparison with a basic encoder alone would have missed that result.

The [checked C writer](../../../docs/fastrows.md) took **11.39 ms**. That is 1.57× faster than the best direct option per stream, with 34 wins in 44 comparisons. On Python 3.15.3 the totals were 18.16 and 11.81 ms, giving 1.54× and again 34 wins. Each total sums eight-round medians on one Apple silicon host. Interpreters repeat the same inputs. The two seeds of an application share the same design.

The writer sorts and escapes labels once. When a tuple arrives, it finds the scalar values that changed. It checks their types and sizes, formats the replacements, then copies the runs of unchanged bytes between them from the previous document. Earlier documents remain valid. An unchanged tuple can reuse the entire reply. A changed reply still needs space for every byte.

## Five hard cases

On Python 3.13 the ten losses came in pairs. A terminal view uses a restricted alphabet. The specialist can insert text directly into a list of fragments and join once. It took 46 microseconds against our 228 on one stream. A replica allocator knows each count fits one digit and every escaped label has the same length. One strided assignment fills all the positions. The route carousel, replacement preview and ranked quiz board also favored specialized code on both seeds. See the [individual results](RESULTS.md) for the full spread.

## Does it still help outside the loop?

The [earlier 22 programs](TRANSFER.md) also include the calculation that supplies each tuple. Keeping the hand-written calculators and changing the writer won all 22 on both interpreters. On 3.13 they took 56.37 ms against 102.52 ms for the better direct choice per stream. These applications were already familiar. In eight views derived from four recorded project histories the writer alone improved by 7.37×, saving just 1.34 ms. Fetching the source and calculating those views were outside this comparison.

A [fresh process](startup/RESULTS.md) reads the input once and writes every line to a regular file. A single four-project export took 45.71 ms on 3.13, close to the faster direct control at 47.80 ms. At 32 passes the corresponding times were 60.98 and 84.00 ms. The prebuilt extension won all eight long rounds on both interpreters. These repeated passes measure reuse of a running process on the same inputs.

Use the optional extension when labels are stable and a process emits many replies. For a lone reply, try the existing encoder first. Even with the binary loaded our first responses cost more in aggregate on both versions. A local build took about 0.2 seconds in the process study. Build once and keep that cost outside request handling.
