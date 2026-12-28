# Photo catalogue review totals

A review panel receives a complete catalogue export after a photographer edits a few adjacent images. It needs current totals while the editor changes ratings, picks, rejects and adjustment flags. The client sends no edit positions.

## Snapshot format

Each synthetic row holds a generated image name, dimensions, a rating from 0 to 5, a review flag and an edit flag. Fields are tab separated and each row ends in LF. A review flag of U means unmarked, P means picked and R means rejected. The edit flag is Y or N.

`cases(seed)` maps the label `Photo catalogue review totals` to 24 snapshots. An empty panel comes first, then a loaded album of 1,000 to 1,200 images and 22 complete exports. Each batch sets one field on one to three neighbouring images. A setting can already have the requested value, so a refresh may repeat a snapshot.

## Exact result

`scan(data)` returns `(counts, prefix, suffix)`. The prefix and suffix hold the first and last three bytes, using all available bytes for shorter inputs. The five counts in the inner tuple are LF bytes and occurrences of the four literal byte strings `b"\tF=P"`, `b"\tF=R"`, `b"\tR=5"` and `b"\tE=Y"` in that order. A five-star pick contributes to both totals. An incomplete row contributes any complete markers it contains. The rule applies to arbitrary bytes and does not validate the file format.

For example, splitting `b"x\tF=P\n"` just before P leaves neither fragment with a complete pick. Combining them restores one pick and one LF. The marker has four bytes and only its first byte is a tab, so two occurrences cannot overlap. Every marker crossing a cut fits inside the left suffix and right prefix together. Neither side can contain a complete marker within those three bytes alone. Thus `merge(a, b)` adds exactly the missing matches. Trimming the joined prefixes and suffixes restores the same context as a full scan. This establishes associativity for summaries of byte strings.

## Online specialist

Each call to `special()` creates an independent panel. Its `apply(data)` method counts a marker on the 4,096-byte page where it starts. The comparison includes the next three bytes in case a change on the following page completes or breaks that marker. LF counts stay within the page. After length changes, the panel rechecks any partial end page. An unchanged snapshot reuses the last immutable answer.

The panel retains one complete snapshot and page counts. A changed multi-page snapshot can require a comparison across the entire input and a sum over every page. Insertions near the front can force a full recount. A snapshot of one page or less uses the direct scan.

Run `python3 -B check.py` on Python 3.10 or later. The checks cover both generated streams, arbitrary binary data, split markers, both merge orders, page boundaries, growth, truncation and earlier replies.
