# Earliest openings for meeting rooms

A calendar shows the first available interval for each room mentioned in a batch of meeting proposals. Every proposal uses the same day and accepts any opening of at least half an hour. Looking up a room does not reserve it.

Each row is a tuple of room number, start minute and exclusive end minute, measured from local midnight. The feed lists free intervals in chronological order, breaking ties by room number. `project(row)` returns the room number. For each request, return the zero-based index of its first row, or −1 if absent. Preserve repeated requests and their order. For example, if the feed lists rooms 205, 601, 205 and 404 in that order, requests for 205, 800 and 404 give 0, −1 and 3.

## Synthetic day

There are 16 buildings with 24 rooms each. One room per building has an all-day hold. Each other room has three or four meetings lasting one to three half-hour slots between 08:00 and 18:00. The generator leaves at least one open slot between meetings and distributes the remaining free slots among the gaps, including the ends of the day. Each room with openings therefore contributes two to five rows.

Both batches use the same feed. The ordinary batch has 48 proposals from one building, covering six favorite rooms including one on hold. The adverse batch reviews 48 distinct rooms across the inventory, including the same held room. It removes repeated lookups within the batch. Both cases leave most room calendars unrequested.

## Baseline and checks

`special(rows, requests)` builds a dictionary by walking the feed backwards. Each earlier row overwrites the later index for its room. For n rows, q requests and r distinct available rooms, this takes expected O(n + q) work and O(r) extra space plus the output. It indexes every opening even when only a few rooms are requested. It handles neither changes during a batch nor duration or time preferences.

Run `python3 -B check.py` in this directory. The checks use an independent forward scan, verify both seeds and cover repeated rooms, tied start times, missing rooms and empty inputs.
