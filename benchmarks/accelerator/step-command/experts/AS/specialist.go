// Package expert advances the repeating tray assembly and inspection roster.
package expert

import "math/big"

type balances struct {
	kits, queued                int64
	kitDays, queueDays          int64
	released, leadDays, minutes int64
}

// Inspection consumes the opening queue before assembly adds any trays.
func (s *balances) day(step [][]int64) {
	rates := step[6]
	s.minutes += rates[0]*s.kits + rates[1]*s.queued + rates[7]
	s.kitDays += s.kits
	s.queueDays += s.queued
	if rates[1] != 0 {
		s.released += s.queued
		s.leadDays += s.queueDays
		s.queued, s.queueDays = 0, 0
	}
	if rates[0] != 0 {
		s.queued += s.kits
		s.queueDays += s.kitDays
		s.kits, s.kitDays = 0, 0
	}
	s.kits += step[0][7]
	s.kitDays += step[2][7]
}

func (s *balances) result() []*big.Int {
	return []*big.Int{
		big.NewInt(s.kits), big.NewInt(s.queued),
		big.NewInt(s.kitDays), big.NewInt(s.queueDays),
		big.NewInt(s.released), big.NewInt(s.leadDays), big.NewInt(s.minutes),
	}
}

// Advance assumes one isolated changeover for each station per roster.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	s := balances{state[0], state[1], state[2], state[3], state[4], state[5], state[6]}
	p := len(schedule)
	if ticks <= int64(p+4) {
		for _, step := range schedule[:min(ticks, int64(p))] {
			s.day(step)
		}
		if ticks > int64(p) {
			for _, step := range schedule[:ticks-int64(p)] {
				s.day(step)
			}
		}
		return s.result()
	}

	// Find the first assembly day and the first later inspection day.
	// Each possible closure can delay this checkpoint by just one day.
	clearDay := 2
	if schedule[0][6][0] == 0 {
		clearDay++
	}
	if schedule[clearDay-1][6][1] == 0 {
		clearDay++
	}
	for _, step := range schedule[:clearDay] {
		s.day(step)
	}

	remaining := ticks - int64(clearDay)
	cycles, tail := remaining/int64(p), int(remaining%int64(p))
	start := s
	var answer balances
	for i := 0; i < p; i++ {
		if i == tail {
			answer = s
		}
		phase := clearDay + i
		if phase >= p {
			phase -= p
		}
		s.day(schedule[phase])
	}

	// All four buffer fields recur at this phase. Only the three totals
	// change. No total increases by more than 1080 units per day.
	answer.released += cycles * (s.released - start.released)
	answer.leadDays += cycles * (s.leadDays - start.leadDays)
	answer.minutes += cycles * (s.minutes - start.minutes)
	return answer.result()
}
