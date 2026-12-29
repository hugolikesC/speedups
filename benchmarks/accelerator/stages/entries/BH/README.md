# Ordering weekly digital sign cues

A signage desk receives asset tickets for a repeating weekly playlist.
Several versions of a slide can share a cue. Staff sort tickets by the
UTC minute of the cue, then by venue, player and layer. Equal keys can
keep input order in a stable sort. The functions return the keys in
ticket order so the caller can use them alongside the original records.

A ticket begins with a 28-byte printable ASCII label, followed by a
vertical bar and a batch and line reference. For example,

    Mon 12:15 AM +05:30 014.07.1|B0000000001-0001

The label uses a three-letter weekday, a two-digit 12-hour clock, AM or
PM, a signed UTC offset in hours and minutes, and a destination with
three, two and one digits. Each field separator is a single space.
The declared offset applies throughout the schedule. Any change of
offset needs a revised label.

The example starts at 18:45 UTC on Sunday, minute 9,765 of the week
beginning Monday at midnight UTC. Venue 014, player 07 and layer 1
give destination number 14,071. The integer sorting key is
9,765,014,071. Six digits suffice for every destination.

## Sharing parts of a key

The direct path decodes the label, converts the clock to a minute of
the week, subtracts the offset and appends the destination numerically.
The batch path first checks for an identical label using its ASCII
bytes. Even when every label differs, several signs can use the same
local start and one sign can have many starts. The batch path caches
the two contributions separately. The destination lookup includes the
offset, which also has its own conversion table.

Let L be the local minute, Z the signed offset in minutes and D the
destination. With W equal to 10,080 and S equal to 1,000,000, the two
expressions below give the same key.

    ((L - Z) % W) * S + D
    (L * S + (D - Z * S)) % (W * S)

Write L minus Z as qW plus a remainder r between zero and W minus one.
The sum inside the second remainder is qWS + rS + D. Removing whole
weeks leaves rS + D, which fits below WS because D is smaller than S.
This is exactly the first key, even when the local cue falls in the
previous UTC week.

All four dictionaries start empty and disappear after the call. Each
stores one entry per distinct value of its part of the label. Short
batches or batches with little overlap can pay for extra slicing,
hashing and storage with few avoided conversions.

## Synthetic records and checks

The generator steps by 1,009 through combinations of 32 venues, eight
players, four layers and 672 quarter-hour starts. The stride shares no
factor with the product, so all 8,192 supported pool positions are
distinct. The seed selects the starting position. Line i uses pool
position i modulo the requested pool size, with i starting at zero.
Each ticket has a distinct line reference.

Run `python3 -B -bb check.py` for hand-worked keys, an independent
duration calculation, every minute on both sides of the week boundary,
recombined offsets and destinations, and permuted and repeated tickets.
