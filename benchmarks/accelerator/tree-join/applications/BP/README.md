# Local build jobs across platforms and targets

Each job requests a platform and a target in a project. Half of new requests prefer the default platform. The rest choose uniformly. After the first job, each draw has a one in ten chance of repeating an earlier job. Retries count separately.

A job selects a compiler and a runner slot for its platform, plus a build mode for its target. Compiler releases can share compatible SDKs. Targets in one project share test suites by mode. Each combination selects one SDK and one test variant. Each project reports the count and sum of weight products. Signed weights model experimental contrasts, with zero marking an unscored choice.

Three compilers, three SDKs per compiler, four slots, three modes and four variants per mode allow at most 432 combinations per job. Every job has at least one. The model assumes portable targets and ignores resource contention and scheduling.
