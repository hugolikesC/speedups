# First waiting ticket by support queue

At shift handoff, agents preview the oldest waiting ticket in each queue
they cover. The snapshot contains one row per pending ticket, ordered by
arrival. Intake order breaks ties within a minute. A lookup leaves the
ticket in place, so repeated requests see the same queue head.

Each row contains the arrival minute, channel (1–3), support desk (1–8),
detected language (1–6) and corrected language (0–6). Zero means triage
left the detection unchanged. A correction replaces the detected language
without changing arrival order. The queue number has the desk as its tens
digit and the effective language as its units digit.

For each integer request, return the first matching zero-based row index,
or −1 if absent. For example, tickets (3, 2, 1, 1, 6), (3, 1, 1, 6, 0)
and (3, 1, 1, 1, 0) give answers (0, 2, −1, 0) for queues (16, 11, 12, 16).

## Synthetic snapshots

Both cases import 36 batches of 18–36 related reports. A batch shares a
channel, desk and detected language. About one ticket in 25 gets an
individual correction. Desk 8 is on standby and receives no generated
tickets. The lookup also supports populated standby queues.

* In the ordinary case, each language team checks four staffed desks.
  The shift lead checks one standby queue and repeats four lookups.
* In the adverse case, a single incident accounts for the first 30 batches.
  The supervisor checks all 48 desk and language combinations. Many
  queues are empty or appear only near the end of the backlog.

## Baseline and checks

The baseline allocates a fresh 100-entry table initialized to −1.
Scanning from newest to oldest overwrites each queue's entry with the
earliest index. Requests then read the table in order. With N tickets
and Q requests, this takes O(N + Q) work and fixed auxiliary space plus
Q answers. This approach relies on a compact two-digit queue code.
It rebuilds the table even for a short request list. Live reassignments
and consuming tickets would require an updated snapshot.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The checks use a separate forward scan that decodes each request and
compares fields directly. They cover both seeds, corrections, tied
arrivals, repeated requests, late matches, invalid codes and exact types.
