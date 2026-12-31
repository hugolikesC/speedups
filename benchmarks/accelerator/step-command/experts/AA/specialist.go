package expert

import "math/big"

// terms returns base + weeks*first + pairs*second for the two large totals.
func terms(base, first, second int64, weeks, pairs *big.Int) *big.Int {
	var linear, higher, sum big.Int
	linear.Mul(weeks, big.NewInt(first))
	higher.Mul(pairs, big.NewInt(second))
	sum.Add(&linear, &higher)
	return new(big.Int).Add(&sum, big.NewInt(base))
}

// Advance handles the seven-field, Monday-start archive schedule.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	weeks, tail := ticks/7, int(ticks%7)
	growth := schedule[6][0][7]
	feeds := state[0] + weeks*growth
	live0 := state[2] + state[1]
	discrepancy := state[5] - state[2] - state[3] - state[4]

	// Arrival rates weighted by the number of saves left in this week.
	// Sunday onboarding happens after that day's intake.
	var previous, current [7]int64
	var intake, rate, weight int64
	writes0 := 3 * live0
	for day, step := range schedule {
		row := step[1+step[2][1]]
		perFeed, batch := row[0], row[7]
		initial := perFeed*state[0] + batch
		copies := int64((6 - day) / 2)
		rate += perFeed
		intake += initial
		weight += copies * perFeed
		writes0 += copies * initial
		current[day] = feeds*perFeed + batch
		previous[day] = current[day] - growth*perFeed
	}

	// Express each snapshot relative to live records on the Monday
	// after all complete weeks. These offsets need only one week's data.
	pending := state[1]
	newest, middle, oldest := state[2]-live0, state[3]-live0, state[4]-live0
	if weeks > 0 {
		pending = previous[5] + previous[6]
		newest = -pending
		middle = newest - previous[3] - previous[4]
		oldest = middle - previous[1] - previous[2]
	}
	var accumulated, saves, savedOffsets int64
	for day := 0; day < tail; day++ {
		accumulated += current[day]
		if day%2 == 0 {
			newest, middle, oldest = accumulated, newest, middle
			savedOffsets += accumulated
			saves++
			pending = 0
		} else {
			pending = current[day]
		}
	}

	// Fold the partial week's saves into the total for complete weeks.
	// Summing three copies of C(i,2) over weeks i gives (weeks-2)*C(weeks,2).
	gain := growth * rate
	fixed := state[6] + saves*live0 + savedOffsets
	linear := writes0 + saves*intake
	higher := 3*intake + growth*weight + (weeks-2+saves)*gain
	offset := discrepancy + newest + middle + oldest

	// Up to 100000 weeks there are fewer than 1.6e13 live records
	// and at most 300003 saves, bounding the sum below 4.9e18.
	if weeks <= 100000 {
		pairs := weeks * (weeks - 1) / 2
		live := live0 + weeks*intake + pairs*gain
		writes := fixed + weeks*linear + pairs*higher
		return []*big.Int{
			big.NewInt(feeds), big.NewInt(pending),
			big.NewInt(live + newest), big.NewInt(live + middle), big.NewInt(live + oldest),
			big.NewInt(3*live + offset), big.NewInt(writes),
		}
	}

	// Over the full domain feeds stay below 9e14. The weekly rate is
	// at most 264 and the weighted rate at most 432. Only the products
	// with weeks or pairs and the resulting sizes need large integers.
	q := big.NewInt(weeks)
	var twice, pairs, triple big.Int
	twice.Mul(q, big.NewInt(weeks-1))
	pairs.Rsh(&twice, 1)
	live := terms(live0, intake, gain, q, &pairs)
	writes := terms(fixed, linear, higher, q, &pairs)
	triple.Mul(live, big.NewInt(3))
	return []*big.Int{
		big.NewInt(feeds), big.NewInt(pending),
		new(big.Int).Add(live, big.NewInt(newest)),
		new(big.Int).Add(live, big.NewInt(middle)),
		new(big.Int).Add(live, big.NewInt(oldest)),
		new(big.Int).Add(&triple, big.NewInt(offset)), writes,
	}
}
