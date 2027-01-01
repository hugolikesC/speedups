# Repeat of the first Python 3.15 pass

A local search for files ran during part of the first Python 3.15 empty-bytecode comparison. We kept that entire pass in the primary tables. This is an additional complete pass on the same inputs and in the same order after the search ended. It includes 864 in-memory calls and 864 launches. It tests sensitivity to another run. It cannot identify a causal effect of the search.

Each ratio divides the sum of per-job control medians by the sum for the candidate. The last column asks whether the two-pass rule would change if we used the repeat with the original second pass. Both ratios have to exceed 1.10 before rounding.

| Boundary | Size | Origin | Control | First | Repeat | Second | Decision changes |
| --- | ---: | --- | --- | ---: | ---: | ---: | --- |
| call | 8 | near | Python | 0.0064× | 0.0064× | 0.0065× | No |
| call | 8 | near | 0.41 | 0.9920× | 1.0017× | 1.0067× | No |
| call | 8 | distant | Python | 0.0066× | 0.0065× | 0.0066× | No |
| call | 8 | distant | 0.41 | 1.0057× | 1.0091× | 1.0078× | No |
| call | 8 | both | Python | 0.0066× | 0.0065× | 0.0066× | No |
| call | 8 | both | 0.41 | 1.0017× | 1.0070× | 1.0074× | No |
| call | 200,000 | near | Python | 49.1123× | 48.1301× | 50.5288× | No |
| call | 200,000 | near | 0.41 | 0.9877× | 0.9900× | 0.9972× | No |
| call | 200,000 | distant | Python | 91.4264× | 89.0841× | 91.5307× | No |
| call | 200,000 | distant | 0.41 | 1.3427× | 1.3512× | 1.3258× | No |
| call | 200,000 | both | Python | 70.2024× | 68.5616× | 71.0904× | No |
| call | 200,000 | both | 0.41 | 1.1647× | 1.1702× | 1.1620× | No |
| empty | 200,000 | near | Python | 1.0013× | 0.9972× | 1.0028× | No |
| empty | 200,000 | near | 0.41 | 0.9856× | 0.9958× | 0.9852× | No |
| empty | 200,000 | distant | Python | 1.1192× | 1.1147× | 1.1434× | No |
| empty | 200,000 | distant | 0.41 | 1.0542× | 1.0458× | 1.0631× | No |
| empty | 200,000 | both | Python | 1.0599× | 1.0555× | 1.0720× | No |
| empty | 200,000 | both | 0.41 | 1.0197× | 1.0206× | 1.0235× | No |
| prepared | 200,000 | near | Python | 1.1913× | 1.1943× | 1.1845× | No |
| prepared | 200,000 | near | 0.41 | 1.0033× | 1.0118× | 1.0006× | No |
| prepared | 200,000 | distant | Python | 1.4149× | 1.4220× | 1.4102× | No |
| prepared | 200,000 | distant | 0.41 | 1.0153× | 1.0156× | 1.0188× | No |
| prepared | 200,000 | both | Python | 1.3047× | 1.3097× | 1.2998× | No |
| prepared | 200,000 | both | 0.41 | 1.0094× | 1.0137× | 1.0099× | No |
