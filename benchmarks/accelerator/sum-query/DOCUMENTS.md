# A second test on the repository’s own documents

[Results](TRANSFER.md) · [Heading example](corpus/SUMMARY.md) · [Predeclared plan](https://github.com/hugolikesC/speedups/tree/3ef5e15eed3310be6df473cad4aa43a0c3bf945d/benchmarks/accelerator/sum-query)

What is the cost of one question about a real project? This experiment uses metadata derived from [a fixed public source tree](https://github.com/hugolikesC/speedups/tree/d29225ad86235f56f2bc1db361702325cbd80742). It tests [24 new formulas](corpus) written for this schema. These are generated questions, without production usage logs. The formulas and specialist implementations were written without the document data. This study reuses a known corpus, so it is a transfer check on a different task, separate from the reserved synthetic comparison.

[Collector](transfer.py) · [Metadata](documents.py) · [Input reader](../fresh-process/corpus/pages.py) · [Commands](run.py) · [Query syntax](../../../docs/sums.md)

The [reader](../fresh-process/corpus/pages.py) lists Markdown paths in sorted order at the pinned revision. It reads Git blobs through one batch operation. The numeric IDs refer to this order. Relative Markdown links are resolved with the same limited pattern and path normalization as in the earlier [batch study](../fresh-process/TRANSFER.md). Each distinct target counts once per source. Folder totals refer to files directly in that directory. Lines come from the byte splitlines method. Headings use a leading sequence of one through six hash signs followed by a space. No full Markdown interpretation is assumed.

| Table | Rows | Four integer fields |
| --- | ---: | --- |
| pages | 3,439 | Document ID, folder ID, bytes, lines |
| counts | 3,439 | Document ID, headings, outgoing links, incoming links |
| links | 3,952 | Source ID, destination ID, source folder, destination folder |
| layout | 3,439 | Document ID, path bytes, folder depth, longest line in bytes |
| sections | 3,439 | Document ID, folder ID, headings, lines |
| folders | 2,756 | Folder ID, documents, KiB rounded up, lines |
| traffic | 3,439 | Folder ID, document ID, outgoing links, incoming links |
| lengths | 3,952 | Source ID, destination ID, source bytes, destination bytes |

## Timed work

Each problem uses two tables, possibly two copies of one table. The parent serializes the pair to JSON. The same file is passed to all four methods. Loading it creates two separate sets of rows even in the self-join cases. The parent verifies the expected integer with two general methods and the specialist and checks the exact bytes of every command. The comparison starts at process launch and stops on exit, including imports, decoding, the calculation and output. Extracting metadata, preparing the file, installation and reply checks are excluded. OS caches and installed bytecode may be warm.

* D evaluates the literal Python comprehension in each application.
* A passes that comprehension as data to the regular checked `sum_query` in version 0.24.0.
* U skips A’s per-row type and range checks on known valid input.
* X uses a hand-optimized implementation written for the particular formula. All paths load the same application file.

Use five fresh processes per method per job, interleaving methods in shuffled blocks. Reverse jobs and commands on the second pass and change from CPython 3.13 to 3.15. This gives 960 process measurements. Report the sum of D medians divided by the sum of A medians, the equivalent for X and U, individual ratios and all win counts. Report A as a consistent twofold win over a rival only if both aggregate ratios reach two and no individual A time exceeds that rival by over ten percent in either pass. Neither this corpus nor the generated questions represent all Python programs.

## Reproduction

Use the pinned Git history and a trusted checkout. Follow the [main installation steps](README.md#run-the-test) to set up the two portable wheel environments. From this directory run

```sh
python3.13 -IBS -bb documents.py
python3.13 -IBS -bb transfer.py 1 "$out/first/bin/python" "$out/document-1.jsonl"
python3.15 -IBS -bb transfer.py 2 "$out/second/bin/python" "$out/document-2.jsonl"
```

The output paths must be new. Each result records machine and interpreter information, module fingerprints, job identifiers, input and answer fingerprints, a method sequence and the corresponding times in nanoseconds.

Run `python3 -IBS -bb audit_documents.py verify` to verify all recorded jobs and regenerate the results table without Git history. With `--inputs` the audit also reads the pinned Git tree and regenerates each input, expected result and specialist check.
