# Power levels across soundstage takes

Each setup starts with work lights, followed by key and fill banks that stop together. On a single stage, subtracting these nested intervals gives the time spent under each background level. Takes occupy disjoint portions of filming. Their first cue spans the take, so matching lamps add directly to its power. One shorter effect splits the duration in two. Only multiple shorter effects need local sorting.

A setup followed by another contains at least 16 cues. A final setup following another contains at least 12. Allowing thirty minutes per possible setup guarantees separate slots. Shorter schedules may overlap, so the solver combines endpoint changes before sweeping. Tiny or irregular batches also use this fallback.

With at most 47 cues per setup, separate slots take expected linear work before sorting the output. Parallel stages can require sorting all distinct endpoints. Neither approach stores power per minute.
