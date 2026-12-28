# Maintaining live displays with smaller dependency sets

A cell replacement can change what a row reads, leave its answer intact or make a completely different answer necessary. The useful question is what information suffices to produce the next answer. A row can sometimes keep a few failed tests, share a function with other rows or infer its answer from two earlier evaluations.

`improved(payload)` processes edits in order. It returns the initial frame and one complete frame per edit, followed by the final cells. Every frame is immutable. Setup, indexing and all retained state belong to one call. Equal writes preserve the prior frame and cell value.

The starting points are reverse read tracking in `optimized` and the specialized reverse indexes, local booking repairs and single-word frame cache in `competitor`. The changes below use established interval covering, function composition and interpolation. Each needs knowledge of the row semantics. An opaque program with arbitrary branches would still need a general mechanism such as tracking reads.

## Booking windows

For every earlier candidate start, keep at least one watched slot below the requested capacity in its window. Also watch every slot of the earliest successful window. If there is no winner, cover all starts with failures.

To find the first possible four-slot window, for example, test slots 3, 2, 1 and 0 in that order. If slot 2 fails, starts 0, 1 and 2 all fail. Watch slot 2 and advance to start 3. Slot 3 already passed, so only slots 6 through 4 need testing next. In general the rightmost failure rules out all remaining starts through that failure. The overlap with the next window is a known successful suffix. The scan never tests the same slot twice in one search.

An unobserved slot cannot invalidate this proof. When a watched failure becomes usable, only windows containing that slot can lose a blocker. Search that local range again, registering replacement blockers even if the answer stays unchanged. When a winner loses slot i, all earlier starts remain impossible and every start from the old winner through i includes the new hole. Resume at i + 1. Old registrations can survive either repair. They add threshold checks but cannot erase a blocker.

The rival registers the prefix through the first winner. For an entirely blocked range of N slots and requested length L, this method initially needs floor(N / L) probes and registrations per row. The rival needs N when L fits. A single repair can still scan the entire remaining range. Over many edits the sets can grow to all row-slot pairs, and a long successful window needs L registrations.

## Shared parcel routes

Each reachable leg stores the whole suffix as two integers. An input time t reaches the destination at `max(t + travel, floor)`. A final leg of duration d opening at o has pair `(d, o + d)`. Prepending it to a suffix with pair `(s, f)` gives `(d + s, max(o + d + s, f))` by distributing addition over maximum. This summarizes every departure time, including future arrivals from rerouting.

Keep predecessor links and the rows starting at each leg. Attach a new tail before releasing the old one, even if their functions agree. Release only legs with neither an incoming active link nor a starting row. Propagate changes backward until the pair agrees with its previous value. No earlier leg can distinguish two equal suffix functions. Only rows starting at a changed function need their times evaluated.

For terminating routes, setup uses linear space and work in the cell and row counts. An update visits newly attached and released legs, the backward propagation region and its starting rows. The rival records each parcel on every leg it traverses and walks whole routes for affected parcels. Shared chains can remove a product of route length and parcel count. A single short route with frequent switches can instead spend more on link maintenance. Noninteger times use literal forward evaluation because reassociating rounded additions can change a reply.

## Captions and widths never seen before

While one visible word changes, the rival can reuse an exact width. This implementation also records the first occurrence and multiplicity of each word per row during initial layout. If every copy lies on the last line, the width change of that line is the multiplicity times the word delta. Earlier lines stay intact unless a shrinking first word might move back. Check that the adjusted line fits or contains just one word. Positive widths make this sufficient for every prefix of the line.

After a second change to the same visible word, keep previously returned frames by width. An edit of another visible word invalidates this index. For a new width bracketed by two stored widths, compare each dependent row's two break lists. Identical lists give the same sequence of accept and reject decisions. Along this sequence every tested width is affine in the edited width, even with repeated words. A linear inequality satisfied at both endpoints holds throughout the interval. Induction over words therefore proves that all those decisions persist.

The last line is also affine. Its slope is the exact integer quotient of the difference in final widths by the difference in input widths. For example, identical breaks and final widths 13 and 21 at settings 2 and 6 imply a final width of 17 at setting 4. For disagreeing breaks, try the last-line test from the lower endpoint or perform a normal layout. Noninteger widths use normal layout.

An exact cache hit needs an expected constant number of dictionary operations. A new width can require comparing long break lists and laying out every dependent row. The sorted search index retains at most the row count plus two widths, dropping interior search points when full. The exact dictionary still refers to all distinct widths for the active word. Monotonically increasing widths with many short lines get no interpolation benefit.

## Checks and interpretation

Run `check.py` with the original trial module and the independent competitor module as its two arguments. It compares both original incremental methods, the competitor and this implementation to direct redraw, including full nested types, previous frames and final cells. The checks include rerouting with equal arrivals, all binary five-slot tables in one edit stream, repeated words, oversized words and all four-word binary sequences at eight limits.

The following counts are derived from the inputs and direct frames. Each pair gives the rival count followed by this method's count. The first two rows cover setup only. The last two include initial layouts and the whole edit stream.

| Work counted | Seed 1 | Seed 2 |
| --- | ---: | ---: |
| Parcel leg visits versus distinct suffix compositions | 384 / 237 | 384 / 240 |
| Initial booking registrations | 390 / 268 | 427 / 282 |
| Full caption layouts on dispersed edits | 252 / 220 | 231 / 199 |
| Full caption layouts on a shared word | 672 / 423 | 672 / 444 |

In the additional 32-parcel shared chain, 4,096 initial leg visits correspond to 128 suffix compositions plus 32 evaluations. The blocked booking example uses 256 initial registrations against 4,096. On 24 long unbroken captions with 33 increasing edits there are 24 full layouts against 816. With many short lines both need 816. Dense booking winners require 960 initial registrations for both methods.

These are different units with different costs. Set operations, arithmetic on large integers, index maintenance, frame comparison and output copies can dominate the saved work. Copying a new frame takes one reference per row. No timing conclusion follows from these counts.

A further application is a production schedule where several orders share finishing stations with fixed processing times and release times. The same suffix pair summarizes completion times if orders do not compete for capacity. Queueing that couples orders would invalidate the independent functions.
