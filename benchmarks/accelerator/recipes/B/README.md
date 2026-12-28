# Picking three proofs for review

A small print shop keeps a text sheet for each pickup day. The proof desk
has three review slots. It checks pending jobs in order of the paper that
would need replacing if the wrong version went to press.

Each frame is a tuple of complete text files in display order. Files use
LF line endings. A pending job occupies one line with this format.

```text
WAIT J10001 v02 signed v01 251 copies 3 pages
```

Job numbers have five digits. Both versions have two digits. A signed
version of `00` means no approval yet. On waiting lines the current version
exceeds the signed version. Copies and pages are positive decimal counts
of up to four and three digits respectively, without leading zeros.
The last word can also be `page`. Headers and `READY` lines are ignored.

## From matches to review slots

Each copy starts on a new sheet and prints on both sides. Job J10001
takes two sheets per copy, or 502 sheets for the run. The desk rounds each
job up to whole 500-sheet reams and breaks ties by the number of versions
since approval. A score of 100 times the ream count plus the version gap
preserves this order because the gap fits in two digits. Equal scores
favor the earlier document, then the earlier line.

`search` finds every waiting line and captures its fields. `map` converts
the two versions and two quantities to sheet count and version gap.
`then` assigns the priority. `top` chooses up to three matching positions,
keeping repeated occurrences distinct. The program uses the current hits
to turn those positions into review links. Moving a job can change its
link even when all the scoring inputs stay the same.

Each result is a tuple of document index, character span, job ID, current
version digits and signed version digits. Indices start at zero. The span
selects the current version digits and excludes its end. A frame without
pending proofs returns an empty tuple.

## Two kinds of revision

The local stream changes one pickup sheet per update. Search can reuse
unchanged files, and different jobs can share a calculation. The turnover
stream opens a fresh week of jobs each time. An unseen file revision
requires a full scan even after a tiny edit. Storing hits, gathering captures and
maintaining the ranking can dominate these short calculations. The
ordinary implementation uses `re.finditer` and a stable descending sort.

Run `python3 -B -S check.py` with the package root on `PYTHONPATH`.
The check covers both streams and a hand-worked sequence with moved
matches, duplicate files, Unicode text, cutoff ties and short queues.
