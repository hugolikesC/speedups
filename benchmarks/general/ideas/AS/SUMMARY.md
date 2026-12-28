# Validating cached ranges with a short journal of writes

A waveform viewer can show either the mean or the minimum and maximum of nine consecutive samples. Each row starts one sample later than its predecessor. Once the view is cached, editing sample 12 can affect rows 4 through 12. If the next request shows only rows 0 through 5, the viewer recomputes rows 4 and 5. It must flag rows 6 through 12 for the next time they appear.

The same problem arises in a catalog that switches between two price lists and a scheduler that checks different sets of prerequisites. Many rows share a setting, requests overlap, and a single edit can affect many answers. The caller selects a mode from a small, fixed set. Each mode gets its own cache. A shared journal records each change once, regardless of how many rows read the cell.

## How a request works

In `experiment.py`, each request applies edits in order and returns rows in increasing index order. Even a request for an empty range commits its edits. A circular journal holds the last 32 changes. Each entry identifies a cell in a fixed array of integers.

The cache allocates tiles on demand. Each tile covers 16 consecutive rows. A new tile starts with 16 empty slots and all 16 dirty bits set. During evaluation, the cache sets the row's bit in a mask for each cell read. Each tile tracks up to 64 distinct cells. A row reading any further cell joins a spill mask and becomes dirty on every subsequent change.

Each tile has a journal cursor. The cache combines the masks for changes since the last visit. Before advancing the cursor, it marks all affected rows dirty, including those outside the requested range. If more than 32 changes have accumulated, the entire tile becomes dirty. The cache recomputes only requested dirty rows. If new changes invalidate every requested row on two consecutive visits, it computes the second slice directly and leaves those rows dirty.

## When reuse is safe

After validation, a clean row still has the same values for every input it read. This includes the values that selected a branch. A deterministic callback will follow the same path again. Bits in these masks accumulate, so a cell read on an abandoned branch can trigger unnecessary work.

Every mutable input must come through the tracked reader or the explicit mode. Callbacks must be pure, total and synchronous. They cannot retain the reader or reenter the cache. Each row must be independent of call order and request boundaries. Results must be immutable and compared by value. A hidden running total violates these assumptions.

## Work observed

The synthetic waveform demonstration returned 3,984 ordered items over 64 requests with 64 input changes. Direct evaluation made 3,984 row calls. The tile cache made 1,331 calls, as did a second cache that checked timestamps for each row's previous inputs. Every reply matched direct evaluation.

The timestamp cache checked 29,172 dependency timestamps. The tile cache made 992 journal probes, each involving a journal read and a mask lookup. These operations have different costs. Starting cold, the tile cache allocated 16 tiles, tracked 11,979 reads and inserted 2,304 reader bits. It also copied all 3,984 output items. These counts depend on the pattern of edits and queries.

With 33 unrelated changes before each of 16 full requests, the journal lost the history needed for reuse. The tile cache made 2,048 calls for 2,048 items. The timestamp cache made 128. Many modes also multiply storage, and one-off requests leave little opportunity to reuse answers.

## A simpler case

When each output depends on a single row and a setting, `trial.py` marks edited positions directly and searches for consecutive dirty bytes. A text editor counts words or letters per line. A sensor chart shows the lowest or highest reading per time bucket. A bitmap editor reports the number of set pixels or the right edge of each scanline. The adverse case replaces the entire bitmap before each preview.
