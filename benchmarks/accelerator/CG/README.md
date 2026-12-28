# Community hall room offers

A booking desk previews the smallest room that can seat each group. Ties go to the earlier room in the hall's preference order. The desk also shows how many complete groups of four could join from the waiting list, capped at two. A preview never reserves a room. Each request is independent and the desk needs one answer in every input position, including repeats.

## Record and answer

Each unsigned 40-bit record holds five bytes. From least to most significant they are the party size and the available seats in rooms A, B, C and D. A zero party cancels a request and zero seats close a room. Each frame supplies a full sheet of these records. There are no separate fields to update.

The score is four times the unused seats plus the zero-based room number, or −1 if no room is assigned. The second stage maps −1 to zero. Codes 1 through 4 identify rooms A through D with fewer than four seats left, 5 through 8 allow one extra group, and 9 through 12 allow two or more.

For example, with capacities 16, 16, 32 and 64, a party of 16 gets room A on the tie and returns code 1. One extra registration moves it to room C with 15 spare seats. Its score is 62 and its final code is 11.

## Two kinds of traffic

The ordinary calendar has 180 time slots across six weeks. Weekly classes recur, with some slots booked separately. Eight common seating layouts include equal-sized studios and rooms unavailable for individual slots. After the opening sheet, one class gains a registrant. Each later refresh revises up to five requests or layouts. A change can alter the waiting-list band without moving the group.

The adverse stream processes independent proposal sheets for a travelling fair. Each sheet covers 96 to 192 requests. Temporary layouts vary by venue and equipment, so a seating configuration may appear only once. Both streams contain 32 frames of synthetic requests.

## Reusing a decision across different party sizes

On first seeing a layout the specialist compares the four capacities directly and computes the final band. On its second occurrence it constructs a 256-byte answer table for all party sizes. The table lives only for that call.

Sort the rooms by capacity and then preference. If consecutive distinct capacities are p and q, the first room at q wins exactly the integer sizes from p + 1 through q. All smaller rooms fail on these sizes and equal-capacity alternatives lose the tie. Begin at p = 0. Skipping repeated capacities preserves the first winner. Size zero and sizes beyond the largest room retain code zero.

Within a winning interval the spare seats descend from q − p − 1 to zero. The last four sizes allow no extra group, the four before those allow one, and earlier sizes allow two. The required codes are therefore a suffix of a common 255-entry sequence for that room. Copying those suffixes fills the table in at most four slices.

A general runtime could separate a reusable configuration from a small varying input, then cache the combined result of both stages. Filling entire intervals requires a proof of where the answer changes. Equal answers at two sampled points alone would be insufficient. Here the sorted capacities and band boundaries provide that proof. For a layout used only twice, building a table can cost more than evaluating both requests directly. Each promoted layout retains 256 answer bytes plus indexing overhead.

Run `python3 -B check.py` to check both seeds against fresh evaluation and an independent selection rule. The checks also reverse arrival order, replay prefixes, verify retained answers and cover every party size on eight boundary layouts.
