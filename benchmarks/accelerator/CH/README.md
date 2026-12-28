# Printer farm batch completion previews

A print desk compares four bays for each proposed order. Each bay has two presses. The order runs on a single eligible press, and the desk quotes the first five-minute deadline at which either press could finish. A zero means no quote. Each preview is independent and reserves no equipment. The board preserves every position, including repeated orders.

## Job and machine data

A ticket contains a bay number from 0 to 3, a paper number from 0 to 3 for plain, gloss, recycled or cover stock, a duplex flag of 0 or 1 and a quantity of 1 to 500 sheets. Its integer code is

`500 * (8 * bay + 2 * paper + duplex) + sheets - 1`

For bay b, presses 2b and 2b + 1 each have four fields. The field name ends with the press number.

* **ready** gives the queue delay from now in seconds, 0 to 14400, or -1 when paused.
* **tray** gives the loaded paper number.
* **simplex** and **duplex** give the effective throughput for the requested mode in sheets per minute, 0 to 200. Zero disables that mode.

The four fields `load_plain`, `load_gloss`, `load_recycled` and `load_cover` give the changeover time in seconds, 0 to 1800. A value of -1 prevents loading that paper. A press with the paper already loaded needs no changeover and assumes enough stock for a full run.

Every frame applies all replacements before quoting. For an available press let D be queue delay plus any changeover and R be its selected positive rate. Its finish time for q sheets is `D + ceil(60q / R)` seconds. The first stage takes the earlier eligible finish or zero if neither press qualifies. The second rounds seconds up to five-minute intervals. For example, with a 120-second delay and 60 sheets per minute, 180 sheets finish at 300 seconds and 181 at 301. Those quotes are 1 and 2 if the partner press cannot finish sooner.

## Worklists

The ordinary stream cycles through five saved lists of inserts, leaflets, photos, programmes and cards. A refresh interleaves the selected list with the previously viewed list. One to three quantities on the selected list are redrawn. Standard quantities recur, while custom quantities vary. Most refreshes change one press's queue estimate, sometimes along with its stock. Other refreshes can change the load delay or leave the farm untouched.

The adverse stream models a shift-wide status feed. New custom orders arrive with queue updates for all eight presses, tray changes, duplex availability changes and a stock update. The same calculation handles both streams. Each runs for 30 frames. The reports are synthetic and omit finishing, splitting a batch and interactions between hypothetical orders.

## Reusing work across quantities

A bay, paper and print mode define a group of 500 consecutive ticket codes. The specialist builds an index from each field to every group it could affect. Changed fields mark groups for repair, including groups where a press or paper was previously unavailable. The initial frame builds all groups.

For a positive deadline number j, the largest order one press could finish by then is

`floor((300j - D)R / 60) = 5Rj - ceil(DR / 60)`

This equivalence includes the rounding to whole seconds because the deadline is integral. Clamp capacities to 0 through 500. The larger capacity of the two presses tells us how many quantities can be quoted by j. Starting at the first positive capacity, fill the newly covered quantities with j. Each stored answer fits in one byte, since even the slowest eligible 500-sheet order finishes within 154 intervals.

The difference between the faster and slower press capacities before clamping never decreases with j. If the faster press is ahead or tied when the slower first covers one sheet, the slower can be dropped. Conversely, if the faster has not pulled ahead at the last deadline before the slower covers all 500 sheets, the slower alone suffices. These tests remove a press only from the current calculation. Its field dependencies stay in the index.

The specialist caches the resulting 500-byte tables by the remaining slope and offset pairs within the job. Equal pairs give equal answers for every quantity even when press identities or exact delays differ. It gathers the frame's answers by ticket code after all repairs.

## Transfer and limits

A runtime could use declared quantity ranges and monotone cost formulas to combine score calculation with deadline rounding. It could then share the resulting table among requests whose quantities differ. A proof of dominance can reduce the cache key while retaining the full set of inputs that could invalidate that proof. Using the rounded table is valid only when callers observe the rounded result. Exact seconds or a requested press identity would require more information.

The active table occupies 16000 bytes. A different pair of effective press profiles can add 500 cached bytes plus metadata. The checks found 239 and 144 distinct unordered pairs across the ordinary streams for seeds 1 and 2. Removing dominated presses left 182 and 114 pairs. For the adverse streams the corresponding counts were 802 and 855 before removal, 782 and 820 after. These counts include all groups, even unused ones. Building whole tables can be wasteful when profiles change often or a group receives few orders.

Run `python3 -B check.py` to compare fresh scoring, independent minute-and-remainder arithmetic and complete specialist replies. Checks include all ticket codes, exact deadline boundaries, unavailable equipment, conditional field reads, clipped capacities at every deadline, and earlier replies after later calls.
