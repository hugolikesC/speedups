# Editing a retail shelf plan

This application uses the `wrap` operation from target AV. A merchandiser places product groups from left to right on shelves with 40 slots. Each positive width is the span of a group that must stay together. Adjacent groups need one empty slot between them. If the next group does not fit, it starts a fresh shelf. A zero reserves a category break and always starts a new shelf, even on an empty shelf.

A read of k returns the zero-based shelf number and occupied span after the first k entries. The initial position is (0, 0). An edit replaces one width at its zero-based position. All answers are returned in event order. Products have fixed positions in the sequence. Shelves have identical capacity and the model ignores height, weight and stock levels.

## Two traffic patterns

- **Ordinary** starts with eight categories of 12 to 20 products separated by breaks. Each of 15 reviews reads the start of a selected range, changes the number of front-facing packages for two to four adjacent groups, and inspects that category's end. Every third review also requests the end of the full plan.
- **Adverse** starts with 128 to 151 groups of boxed goods on a continuous display. Each of nine promotion drafts expands a range near the front. The planner checks a later sign position and the display end, then undoes the promotion and checks the end again.

The text preview in AV edits word widths. Here the planner reallocates space among neighboring products in multiples of their package widths and checks category boundaries or sign positions. Early expansions can change the number of shelves needed across the whole display.

## Specialist

The absolute shelf number has no effect on whether a group fits. For each full block of 16 entries, the specialist remembers the number of shelves advanced and the outgoing occupied span for each incoming span encountered. A read starts at (0, 0), composes complete blocks, then packs up to 15 remaining entries directly. A changed width clears only its own block's table. All tables start empty on each call. No future events are inspected.

For example, 64 groups of width 9 finish at (15, 39). Changing the first four widths to 19 moves the end to (16, 39). After the fourth group, every occupied span again agrees with the earlier plan, but each shelf number is one higher. A repair that requires the entire absolute state to match cannot reconnect on that suffix. The relative block transitions can still apply.

Each table has at most 41 entries. An edit may clear that many, and a read visits every complete block of its prefix even on cache hits. Each cache miss packs 16 groups. Repeated reads of unchanged prefixes can favor a full prefix cache. Storage for the plan, block tables and replies is linear in the number of entries plus the number of reads.

Run `python3 -B check.py /path/to/trial.py` in this directory. It checks both seeds, the example above, exact fits, empty shelves, repeated edits and partial reads against an independent simulation of remaining shelf space.
