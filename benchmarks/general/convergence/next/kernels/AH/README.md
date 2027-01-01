# Evaluating histories by adding verified cycle offsets

An event table can describe reversible motion even when the state numbers look unrelated. Examples include advancing and backing up through a carousel, cycling display modes and moving independent counters through different periods. A conventional loop needs the previous state before it can address the next table entry. When a cycle description can be verified, each event instead contributes an offset independent of the running state.

## Contract

`kernel` processes H histories over S states and A event types. History i starts at `start[i]`, applies `table[event][state]` for each byte in order and writes its final state to `result[i]`. S and A range from 1 to 256. H ranges from 0 to 128. Histories contain at most 65,536 events each and 262,144 in total. Valid state and event indices start at zero. Each table row contains exactly S bytes. All inputs are immutable and may share storage. The H output bytes must be disjoint from every input. There is no persistent state.

## Finding and verifying the coordinates

The kernel starts by copying the initial states. When the batch has at least 2(S + A) events, it checks each row for a constant output by comparing adjacent entries. The last constant event fixes the state independently of its prefix. Only the suffix after that event remains. This includes the case of an empty suffix.

With at least 4SA events remaining, the kernel selects the first nonconstant, nonidentity row. If there is none, every remaining action is the identity. A numerical rotation suggests the ordinary state order, even if its stride has a common factor with S. Otherwise the kernel follows the selected row from each unvisited state. Returning to the root closes a cycle. Encountering any other previously visited state rejects the proposed coordinates.

Let a cycle have order c and length m. For each nonconstant event a, the image of c[0] proposes an offset k in this cycle. The verifier checks every position j against the equation

```text
table[a][c[j]] = c[(j + k) mod m]
```

A missing image or any disagreement rejects the entire proposal before it changes any result. On success every step preserves cycle membership. Induction gives the final position as the initial position plus the sum of that cycle's event offsets, reduced modulo m. Different cycles may have different offsets for one event. Fixed points require no work, and a unary alphabet permits multiplication by the length. The largest possible accumulated value is 255 × 65,537, which fits in 32 bits.

For example, take the cycle `(0, 2, 1, 3, 4)` with forward and backward events. A reset to state 0 followed by forward, forward and backward ends at state 2. In cycle coordinates the calculation is `(0 + 1 + 1 + 4) mod 5 = 1`. The numerical state at position 1 is 2. A tiny batch can use the direct loop for the same answer.

## Bounded fallback

* For a remaining length n of at least 32S, test the last d events, where d is the smaller of 255 and floor(n/32). Two distinct outcomes rule out a constant suffix. If the samples meet, start again with all S states and keep the distinct images after each step. Each surviving image is written at or behind the current read position. A separate byte tag per state distinguishes steps 1 through 255. A singleton proves independence from the prefix. The rest of the suffix then runs once. An inconclusive test leaves the original job intact. Probing costs at most 2d table reads, image expansion at most floor(n/8), and finishing at most d, plus initialization and deduplication.
* For at most 16 symbols, compile pairs when at least 8SA² events remain. Use groups of four for at most four symbols and at least 12SA⁴ remaining events. The first event is the least significant radix-A digit. Appending event a applies its row to every previous output. The new rows for nonzero a occupy disjoint higher slots. Processing a = 0 last permits entrywise replacement of the source. This proves the composed rows by induction. A width w processes a job with floor(n/w) composed lookups and n mod w scalar tail steps.
* Otherwise process four histories together up to their shortest remaining length. Retain the updated state at the original output index. Refill finished slots from the end in descending slot order so each active history advances exactly once per round. The final one to three jobs run directly.

## Costs and limits

For N input events, total work is O(H + N + AS) with the fixed byte alphabet. Verification takes O(AS) work. Building pairs writes S(A + A²) entries and building groups of four writes S(A + A² + A³ + A⁴). The admission thresholds bound these writes by one quarter or one third of the remaining event count respectively.

The offset and composition tables reuse one 32,768-byte buffer. Only nontrivial cycles need offsets. Their starting positions in the concatenated order are at least two apart, so integer division by two gives distinct slots below 128. The composition thresholds also bound the final table by 32,768 bytes. With four-byte unsigned integers and eight-byte pointers the largest path has 37,632 bytes of named arrays, plus scalar locals and call frames. No heap storage or input padding is required.

An unused row can defeat the rotation test. Compatible rotations can also escape detection when the chosen row gives too fine a partition. Rare resets may cause a backward scan of an entire history. Noncommuting permutations never collapse, and short jobs or poor table locality may favor simple interleaving. The thresholds are work budgets, with no measured runtime claim.

## Checks

Compile `kernel.c` and `check.c` together as C11. The checker compares each output and surrounding canaries with scalar evaluation. It exhausts all two-symbol tables on two or three states with all words through length four and all starts. Additional cases exercise inverse pairs, separate cycles, a late failed verification, mixed reset positions, inconclusive suffix probes, maximum table and history sizes, both block widths and their tails, aliasing and uneven refills.
