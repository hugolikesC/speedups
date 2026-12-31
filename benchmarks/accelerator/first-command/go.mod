module speedups.local/first

go 1.23.0

require (
	speedups.local/query v0.0.0
	speedups.local/ranges v0.0.0
	speedups.local/steps v0.0.0
	speedups.local/walks v0.0.0
)

replace speedups.local/query => ../query-command

replace speedups.local/ranges => ../range-command

replace speedups.local/steps => ../step-command

replace speedups.local/walks => ../walk-command
