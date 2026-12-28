# Freight transfer platform shortlist

A timetable editor compares freight handoffs at a terminal. A manifest lists possible combinations of incoming train, platform, outgoing service and planned start. The editor shows the eight positions with the largest time buffers. Two consignments may have identical options and can both appear. The shortlist is a preview. It does not reserve a platform or resolve conflicts between selected options.

## Input and scoring

Times are whole minutes within one day. A value of −1 means unavailable. Fields use a decimal ID without leading zeros. Incoming estimates use `eta_0` through `eta_31`, platform release times use `free_0` through `free_15` and dispatch deadlines use `cut_0` through `cut_31`. Every referenced field must exist. All replacements in a frame take effect before evaluation.

An item packs a start tick from 0 through 287 followed by five incoming ID bits, four platform ID bits and five outgoing ID bits. A tick is five minutes. The item can be constructed as `((tick * 32 + incoming) * 16 + platform) * 32 + outgoing`.

Three margins must be nonnegative.

* Staging takes five minutes after arrival. Its margin is the planned start minus arrival minus five.
* The platform margin is the planned start minus the platform release time.
* The transfer takes fifteen minutes. Its margin is the dispatch deadline minus the planned start minus fifteen.

The score reports the first unmet requirement in that order, using −1 for an unavailable resource. Otherwise it returns the smallest margin. A negative score maps to band zero. Feasible scores start at band one and gain a band per full five minutes of buffer, capped at five. Ties favor earlier positions, including when fewer than eight options are feasible.

For example, an 08:20 transfer with an 08:10 arrival, an 08:11 platform release and an 08:55 deadline has margins of 5, 9 and 20 minutes. Its five-minute minimum gives band two. Moving the arrival a minute earlier leaves it in that band.

## Two editing sessions

Each stream has 32 frames and 60 timetable fields. The ordinary session rotates among four manifests for transfer waves fifteen minutes apart. Their platform pools overlap. A dispatcher revisits the same consignments after small timetable changes, temporary platform closures and reopenings. Some visits change no inputs.

The disruption session revises 10 to 20 fields together and rebuilds the options with alternate transfer starts and connections. A similar collection in a different order has different position identities. It cannot simply reuse an earlier shortlist.

## Specialist and transfer to other calculations

The specialist rounds each release up to a tick after adding any staging time. It rounds the deadline down after subtracting transfer time. This transformation is exact because the planned start T is an integer tick. For a release minute r, floor((5T − r) / 5) equals T − ceil(r / 5). For a deadline minute d, floor((d − 5T) / 5) equals floor(d / 5) − T. Rounding down commutes with taking the minimum. Any failed requirement forces band zero, so it is safe to use all three constraints when computing the band directly.

Each ordered manifest keeps one byte per position and its most recent rounded timetable. The first evaluation scans the options. A return with a changed timetable builds reverse links from fields to positions if needed. Comparing against that manifest's own snapshot catches changes made while other tasks ran and skips fields restored before the next visit. Only positions linked to changed ticks need updating. When those lists together reach the manifest length, a single scan bounds repeated work.

A reusable ranking rule applies even without the rounding identity. Retain the previous eighth-place pair of band and negative position. If every changed position stays strictly below that pair both before and after its change, the old winners retain their order and no outsider can displace them. Keep the updated bands for later frames even when reusing the result. If this test fails, search the byte array from the highest band down, visiting positions in ascending order within a band.

On the two ordinary seeds, 9 and 15 of the 28 revisits had identical bands. Another 8 and 4 respectively changed only positions below the cutoff. Each disruption stream had 32 distinct orders, leaving no such reuse. These are counts from full recomputation. Looking up a manifest still hashes its tuple. Snapshot copies, reverse links and retained pages use memory, and a new ordering requires fresh evaluation. Normalizing dependencies requires proof that the transformed inputs preserve the observable result. The ranking rule needs only exact changed scores and a fixed tie order.
