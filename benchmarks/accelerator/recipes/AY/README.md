# Garden exhibit signs on a circular route

A public garden arranges pots on a continuous loop of benches. A draft lists the pots in walking order, with one ASCII byte from A through H per exhibit theme assignment. Each contiguous group of the same theme needs one printed sign. Matching groups at the two ends meet on the loop. For example, AABAA needs two signs, one for the four pots marked A and one for B. An entirely uniform loop needs one sign.

Each pot and each sign holder takes one bench slot. A sheet yields eight signs. The input pairs available slots and sheets with a sequence of complete draft snapshots. Each draft is an alternative plan evaluated against the same supplies. The reply for each is the number of signs, whole sheets required, total slots required and a Boolean decision to release the print job. An empty plan stays on hold. Any other plan can proceed when both requirements fit, including exact fits.

## Updating the order

The ordinary solution counts runs with a byte pattern, then merges the end groups if necessary. The integrated solution scans the first snapshot with a state for each preceding theme and a distinct start state. The first pot and every theme change each add one. The terminal state identifies the last theme for the loop correction, which only applies when the linear count exceeds one.

For every later snapshot, bounds finds the longest common prefix and then the longest disjoint common suffix. The scanner replaces the remaining old interval with the corresponding new bytes in one edit. The application keeps the unmodified snapshot for the next comparison. A change can affect a retained neighbor. In AABBAA, replacing the second B with A starts a new run at the edited pot. The unchanged AA suffix now continues that run, so the sign count stays at two. Replacing the same B with C leaves the suffix responsible for starting a run and raises the count to three.

The local stream revises short stretches of the same plan. The scanner can reuse sections once their incoming theme agrees with a saved state. The turnover stream considers fresh proposals. Little may survive a splice, and widely separated changes can cover most of the plan. Comparing snapshots, copying replacement bytes, preparing the table and maintaining the index all cost work. The ordinary pattern runs directly over the bytes and only collects one match per linear group.
