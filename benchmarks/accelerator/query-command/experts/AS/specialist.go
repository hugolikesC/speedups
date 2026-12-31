package expert

import "math/big"

type moments struct {
	count, lines, squares int64
}

func (m moments) with(x int64) moments {
	return moments{m.count + 1, m.lines + x, m.squares + x*x}
}

// Sum (x-y)^2 over all y in this group. Even twice the result fits
// int64, since there are at most 16384 differences of size at most 2e6.
func (m moments) distance(x int64) int64 {
	return m.squares + m.count*(x*x) - 2*m.lines*x
}

// Contributions are nonnegative. Save a full partial sum before adding
// the next contribution if the addition would exceed signed precision.
type total struct {
	part    int64
	wide    *big.Int
	scratch big.Int
}

func (s *total) flush() {
	if s.wide == nil {
		s.wide = big.NewInt(s.part)
	} else {
		s.wide.Add(s.wide, s.scratch.SetInt64(s.part))
	}
	s.part = 0
}

func (s *total) add(v int64) {
	if s.part > (1<<63-1)-v {
		s.flush()
	}
	s.part += v
}

func (s *total) result() *big.Int {
	s.flush()
	return s.wide
}

// Solve sums squared differences in column 3 for all ordered pairs
// with equal column 2, taking left and right in source order.
func Solve(left, right []Row) *big.Int {
	// Swapping the build and probe roles preserves the equality and
	// the square. Neither input slice is reordered.
	build, probe := left, right
	if len(build) > len(probe) {
		build, probe = probe, build
	}
	if len(build) == 0 {
		return new(big.Int)
	}
	if len(build) == 1 {
		key, x := build[0][2], build[0][3]
		var sum int64
		for i := range probe {
			if probe[i][2] == key {
				d := probe[i][3] - x
				sum += d * d
			}
		}
		return big.NewInt(sum)
	}

	// Close heading counts can use a small direct table. The first
	// observed key chooses its block. Other signed keys use a lazy map.
	const width = 128
	base := build[0][2] &^ (width - 1)
	var dense [width]moments
	var sparse map[int64]moments

	same := len(build) == len(probe)
	var answer total
	for i := range build {
		k, x := build[i][2], build[i][3]
		var before moments
		if j := uint64(k - base); j < width {
			before = dense[j]
			dense[j] = before.with(x)
		} else {
			if sparse == nil {
				sparse = make(map[int64]moments)
			}
			before = sparse[k]
			sparse[k] = before.with(x)
		}
		if same {
			if probe[i][2] != k || probe[i][3] != x {
				same = false
			} else {
				// The diagonal contributes zero. Both orders of each
				// earlier pair contribute the same squared difference.
				answer.add(2 * before.distance(x))
			}
		}
	}
	if same {
		return answer.result()
	}

	// A mismatch invalidates the provisional pair sum. The completed
	// index still represents every physical row on the build side.
	answer.part = 0
	if answer.wide != nil {
		answer.wide.SetInt64(0)
	}
	for i := range probe {
		k, x := probe[i][2], probe[i][3]
		if j := uint64(k - base); j < width {
			answer.add(dense[j].distance(x))
		} else if sparse != nil {
			answer.add(sparse[k].distance(x))
		}
	}
	return answer.result()
}
