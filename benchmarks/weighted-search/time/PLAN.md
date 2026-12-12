# Timing plan for the already disclosed file searches

This is a follow-up to the [whole-file experiment](../PROTOCOL.md). Its
byte totals and all query outcomes were already public before this plan.
Fix the following choices before timing. No tuning, exclusions, new
priorities or new workloads based on elapsed times.

- Use [the same declaration](../plan.json), all 338 blobs from the pinned
  public tree, and every one of the 32 probes with equal weight. Preserve
  exact UTF-8 patterns, including whitespace. Require the complete match
  sets to agree with the archived fixture. Read and verify the Git objects
  once before timing. Keep all files in memory.
- Eight supplied orders, including natural path order and small files
  first, compete with two deterministic derived orders. Sort by earliest
  cumulative solo completion, breaking ties by block ID, for the unguarded
  order. Protect natural with the fixed cap 11/10 via the public
  `guarded.protect` and use its deterministic order. Do not sample a
  lottery. Use the same direct Python loop and native byte containment
  for all ten orders. Each prepared stream is a tuple of references to
  the original bytes.
- Include two additional controls in path order. Join once and retain
  the packed bytes for one native containment call per query, or join
  inside every query with no retained copy. Use byte FF between files.
  It cannot occur in the UTF-8 encoding of any valid pattern, so a match
  cannot span a boundary. All methods encode each query inside the timer
  and return one Boolean. Do not cache answers.
- Use `perf_counter_ns` wall time. Primary measurement is one complete
  32-query sweep including result list construction, with no separate
  query clocks. Precompute a shuffled query order shared by all methods
  in each round. Compare median sweep times and paired wins against
  natural. Also identify the fastest fixed supplied order and fastest
  method by median. Retain ties. Keep every observation.
- In a separate diagnostic phase time individual lookups. For each query
  report guard versus natural bytes and median elapsed times, including the
  number above 1.1 times natural, plus hit/miss and native-shift summaries.
  Short calls include timing overhead. These measurements are descriptive.
  The byte cap implies no elapsed-time or latency guarantee.
- Measure setup from supplied priority IDs separately. Include reference
  tuple construction, derived ordering and the full public guard planner,
  which computes a lottery too. Natural and join-per-call consume the
  existing file tuple directly. Separately time regeneration of all
  priority IDs from metadata. Exclude Git reads, correctness checks and
  random order generation from all timers.
- Use seed 660731. Run two shuffled cyclic rotations for each phase,
  with every method at every ordinal position twice, for 24 rounds.
  The per-query phase shares the same method order across queries within
  a round. Two untimed complete sweeps precede the primary phase.
  Record raw nanoseconds, all method and query orders, byte charges, source
  hashes and runtime information. Compare every result to the fixture.
  Report setup and warm times separately, without a cold-start claim.
