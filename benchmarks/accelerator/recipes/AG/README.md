# Theatre rehearsal change cards and crew calls

The stage manager revises a running order while the company rehearses scene changes. Each entry needs a card showing how much time to allow, what to move and which crew calls to highlight. A short block can be repeated several times in the same order.

## Booking and rendering

The input contains initial field pairs and a sequence of frames. Each frame replaces the listed fields before displaying its ordered tuple of cue IDs. A cue field holds a version key and a booked duration in seconds. Each version field holds a nonempty tuple of recent run durations, the working notes and an extra instruction for an overrun. Durations are positive whole seconds. Cue IDs and version keys belong to separate sets of strings. Each booking refers to an existing version.

Several cues can use the same scenery. A booking can switch from bringing in a real piece to marking its place with tape. The watched calculation reads the booking and only its selected version. The first transformation rounds the slowest recorded run up to a multiple of 15 seconds and selects the extra instruction only when the booking falls short. The second formats the card. Different trial logs can produce identical plans or identical cards.

For example, a slowest run of 30 seconds fits a 30 second slot. A 31 second run calls for 45 seconds and adds a 15 second hold to the card. If the extra instruction includes `@DECK(+0s)`, the deck call now appears in the highlights.

## Calls in the finished text

The search consumes the rendered cards. A call starts with an at sign at the beginning of the text or after a non-word character, followed by two to eight uppercase ASCII letters. Parentheses enclose a sign, one to three decimal digits and a lowercase s. The signed offset is relative to the start of the change. For example, `@LX(-5s)` calls lighting five seconds early.

Each reply preserves every occurrence in running order. Each row contains the cue ID, complete card and all calls in text order. A call contains its half-open character span in the card, department and signed seconds. Searching after rendering gives the editor the actual highlight positions, including shifts from the header and any added instructions.

## Reuse and cost

The local stream revises one booking or log at a time and periodically changes the repeated block. Turnover revises many bookings and logs and rearranges the run. The watched program can reuse unaffected choices and equal intermediate plans. Search can reuse matches for identical card text, including cards shared by different cue IDs. The direct version reads the current fields, renders each card and scans it with one compiled expression. For short notes or frequent rewrites, tracking reads, comparing tuples and storing match details can cost more than fresh rendering and scanning. Both paths assemble the full reply on every frame.
