# Finding rental returns in reader uploads

A rental depot reconciles its list of equipment due today against scans
uploaded across the depot network. Each request is the full numeric asset
tag. The answer is the zero-based position of the first matching upload,
or −1 when absent. The result tuple preserves request order and duplicates.
A missing scan alone cannot establish whether an item was returned.

Each record contains five integers in order.

| Field | Meaning |
| --- | --- |
| Minute | Event time in minutes after opening |
| Depot | Two-digit code of the receiving site |
| Local setting | 0 for a full tag, 1 for a local serial |
| Scan | Number transmitted by the reader |
| Stage | 0 for intake, 1 for placement on a rack |

A tag combines a two-digit home depot and a five-digit serial, including
leading zeros. A local reader can omit the prefix only for its own depot's
assets. A return elsewhere always uses a full tag. For example, local
serial 7 at depot 12 and full tag 1200007 identify the same item.
`project(row)` reconstructs this number. Both stages count as evidence.

`cases(seed)` generates a matched pair of batches for eight depots. Each
depot expects 72 to 80 distinct assets. Some remain outstanding, and some
arrive at a different site. Intake and rack scans can use different settings.
Full readers upload every five minutes and local readers every thirty.
Records are ordered by upload batch, then event minute, with stable ties.
A rack scan can arrive before its intake scan. The ordinary case includes
all uploads. The adverse case loses the audited site's connection partway
through the day. Other sites continue reporting against the same manifest.

`special(rows, requests)` builds a fresh dictionary using the first index
for each reconstructed tag, then looks up the manifest. For R scans, D
distinct tags and Q requests, expected work is O(R + Q) with O(D) index
space and O(Q) output space. This assumes valid reader settings and stable
tag ownership for the batch. It does not infer event chronology or resolve
incorrectly configured readers.

Run `python3 -B check.py` with Python 3.10 or newer. The checks use a
separate decimal decoding and ordered search. The columns are seed, case,
scans, distinct tags, requests and missing tags.
