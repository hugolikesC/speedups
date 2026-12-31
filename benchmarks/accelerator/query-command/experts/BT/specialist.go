package expert

import "math/big"

type widthStats struct {
	count, sum, squares int64
}

func (g *widthStats) include(w int64) {
	g.count++
	g.sum += w
	g.squares += w * w
}

type squaredSum struct {
	pending int64
	wide    big.Int
}

// Every added amount is nonnegative and individually fits in signed int64.
func (s *squaredSum) add(amount int64) {
	const maximum int64 = 1<<63 - 1
	if s.pending > maximum-amount {
		var old big.Int
		s.wide.Add(&s.wide, old.SetInt64(s.pending))
		s.pending = 0
	}
	s.pending += amount
}

func (s *squaredSum) result() *big.Int {
	if s.wide.Sign() == 0 {
		return s.wide.SetInt64(s.pending)
	}
	if s.pending != 0 {
		var part big.Int
		s.wide.Add(&s.wide, part.SetInt64(s.pending))
	}
	return &s.wide
}

// Sum the ordered pairs within one group. For at most 2048 rows,
// twice either product is bounded by 2 * 2048^2 * 10^12.
func (s *squaredSum) within(g widthStats) {
	if g.count < 2 {
		return
	}
	if g.count <= 2048 {
		s.add(2 * (g.count*g.squares - g.sum*g.sum))
		return
	}
	var a, b big.Int
	a.SetInt64(g.count)
	a.Mul(&a, b.SetInt64(g.squares))
	b.SetInt64(g.sum)
	b.Mul(&b, &b)
	a.Sub(&a, &b)
	a.Lsh(&a, 1)
	s.wide.Add(&s.wide, &a)
}

// Solve sums squared width differences for every ordered pair of rows
// with matching path lengths. The contribution is symmetric in the tables.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	if len(left) > len(right) {
		left, right = right, left
	}
	if len(left) == 1 {
		key, width := left[0][1], left[0][3]
		var total int64
		for i := range right {
			if right[i][1] == key {
				diff := width - right[i][3]
				total += diff * diff
			}
		}
		return big.NewInt(total)
	}

	lo, hi := left[0][1], left[0][1]
	same := len(left) == len(right)
	for i := range left {
		key := left[i][1]
		if key < lo {
			lo = key
		}
		if key > hi {
			hi = key
		}
		// Comparing the two relevant fields also covers separately stored copies.
		if same && (key != right[i][1] || left[i][3] != right[i][3]) {
			same = false
		}
	}

	var groups []widthStats
	var ranks map[int64]int
	span := hi - lo + 1
	if span <= 2*int64(len(left)) {
		groups = make([]widthStats, int(span))
		for i := range left {
			groups[left[i][1]-lo].include(left[i][3])
		}
	} else {
		// Assign dense slots only to keys that actually occur.
		ranks = make(map[int64]int)
		groups = make([]widthStats, 0, len(left))
		for i := range left {
			key := left[i][1]
			slot, found := ranks[key]
			if !found {
				slot = len(groups)
				ranks[key] = slot
				groups = append(groups, widthStats{})
			}
			groups[slot].include(left[i][3])
		}
	}

	var answer squaredSum
	if same {
		for i := range groups {
			answer.within(groups[i])
		}
		return answer.result()
	}
	for i := range right {
		key := right[i][1]
		if key < lo || key > hi {
			continue
		}
		slot := int(key - lo)
		if ranks != nil {
			var found bool
			slot, found = ranks[key]
			if !found {
				continue
			}
		}
		g := &groups[slot]
		width := right[i][3]
		// At most 16384 squared differences, each at most 4 * 10^12.
		answer.add(g.squares + width*(g.count*width-2*g.sum))
	}
	return answer.result()
}
