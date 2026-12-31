# Counting compatible builds by project

This solver uses the fixed six-table BP schema. It groups SDKs by binary interface and extends each compiler with its compatible SDKs. Each runner then contributes all matching compiler and SDK choices for its platform. Separately, test variants are grouped by suite and combined with build modes by target.

For each job, the platform choices and target choices are independent. Multiplying their counts gives the number of complete builds. Distributivity gives the weighted total by multiplying both weight sums and the job weight. Each retry contributes separately to its recorded project. Zero totals retain their counts.

Consecutive suites and targets accumulate locally. When a key returns later, its stored totals are restored. Dictionaries accept sparse signed keys. They require space for distinct keys even if few jobs use them. Only the final project totals are sorted.
