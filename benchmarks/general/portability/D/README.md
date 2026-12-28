# Find the oldest pending contact for a support ticket

Sixty departments issue ticket numbers independently. A handover screen links each saved ticket card to its first unanswered message in a shared inbox. Several agents can flag the same ticket. Opening a card does not remove a message.

A row contains four integers in order, the arrival minute, department, local ticket number and contact sequence number. The inbox is sorted by arrival minute, with the remaining fields breaking ties in that order. The printed ticket number consists of a two-digit department followed by six local digits. For example, department 12 and ticket 47 give 12000047. The inbox stores both fields separately. A department does not reuse a number while that ticket has pending messages.

For every card, return the first zero-based row index with that ticket number or −1 if it is absent. Keep card order and duplicates. If two messages refer to the same ticket, the earlier row wins.

## Generated checklists

Both checklists use the same immutable snapshot. Each department marks one of 7 to 15 recent tickets and has a card saved from the previous shift. Six of the 60 recently marked tickets have already cleared. All other recent tickets are still open. Twelve of the 60 older tickets remain open. Six open tickets in each checklist have a follow-up message and an extra card on a supervisor’s list.

* The ordinary checklist uses the recent cards and six reminders.
* The adverse checklist uses the older cards and six reminders. Most old cards require confirming that a message is absent.

The generator uses a local seeded random stream. Initial messages fall in two eight-hour shifts. A follow-up arrives after the first message and no later than minute 960. The number of open contacts ranges from 438 to 918. Each checklist has 66 requests. The fixed proportions are synthetic assumptions. The exercise covers one snapshot without concurrent arrivals, acknowledgments or reassignment.

## Baseline and checks

The baseline builds a dictionary for the requested numbers inside each call. Walking the rows backward overwrites any later match with the earlier index. It always examines the whole inbox. It makes one membership test per row and one final lookup per card, with one dictionary entry per distinct requested number.

Run `python3 -B check.py` with Python 3.10 or newer. A separate forward scan splits each printed number into its two fields. The checks cover both input seeds, reversed cards, matching local numbers in different departments, first and last positions, missing tickets and a changed snapshot.
