package expert

import "math/big"

func counters(score, streak, pending int64) []*big.Int {
	return []*big.Int{big.NewInt(score), big.NewInt(streak), big.NewInt(pending)}
}

// bonus sums the streak lengths earned by a consecutive run of hits.
// Callers bound the product before division, even for a long streak.
func bonus(streak, hits int64) int64 {
	return hits * (2*streak + hits + 1) / 2
}

// Advance scores a repeating phrase with one checkpoint on beat two or
// three and an optional miss on the penultimate beat. Inputs are validated
// generator snapshots in posted score, streak, pending bonus order.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	score, streak, pending := state[0], state[1], state[2]
	if ticks == 0 {
		return counters(score, streak, pending)
	}

	length := int64(len(schedule))
	full, tail := ticks/length, ticks%length
	// The second beat's pending coefficient is one exactly at a payout.
	checkpoint := 3 - schedule[1][0][2]
	payouts := full
	if tail >= checkpoint {
		payouts++
	}

	// Sum each required offset once. Each checkpoint includes an extra
	// point for its new streak, which the bonus calculation counts below.
	var prefix int64
	for _, step := range schedule[:tail] {
		prefix += step[0][3]
	}
	score += prefix - payouts
	if full != 0 {
		whole := prefix
		for _, step := range schedule[tail:] {
			whole += step[0][3]
		}
		score += full * whole
	}
	if payouts == 0 {
		return counters(score, streak+ticks, pending+bonus(streak, ticks))
	}

	if ticks >= length-1 && schedule[length-2][1][3] == 0 {
		// After a miss, one ordinary hit precedes the next phrase.
		repeat := bonus(0, checkpoint+1)
		score += pending + bonus(streak, checkpoint) + (payouts-1)*repeat
		if tail == length-1 {
			return counters(score, 0, 0)
		}
		streak = tail + 1
		pending = bonus(0, streak)
		if tail >= checkpoint {
			pending -= repeat
		}
		return counters(score, streak, pending)
	}

	// No miss has occurred. At most eight hits remain unpaid, so even at
	// 10^15 beats their sum fits without subtracting two huge totals.
	last := (payouts-1)*length + checkpoint
	unpaid := bonus(streak+last, ticks-last)
	score += pending
	if last <= 3_000_000_000 {
		// The starting streak is at most 12. The undivided product is
		// at most 3e9 * (3e9 + 25), and the base score is below 1.02e17.
		return counters(score+bonus(streak, last), streak+ticks, unpaid)
	}
	posted := new(big.Int).Mul(big.NewInt(last), big.NewInt(2*streak+last+1))
	posted.Rsh(posted, 1)
	posted.Add(posted, big.NewInt(score))
	return []*big.Int{posted, big.NewInt(streak + ticks), big.NewInt(unpaid)}
}
