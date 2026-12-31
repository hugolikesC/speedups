package expert

import "math/big"

type moments struct {
	count, sum, squares int64
}

// The sum of squared differences against this group is nonnegative.
// Each of its at most 16384 summands is at most 4000000000000.
func (m *moments) cost(x int64) int64 {
	return (m.count*x-2*m.sum)*x + m.squares
}

// Only the running total across probes can exceed the signed word size.
type exactSum struct {
	chunk int64
	large *big.Int
	temp  big.Int
}

func (s *exactSum) flush() {
	if s.large == nil {
		s.large = big.NewInt(s.chunk)
	} else {
		s.large.Add(s.large, s.temp.SetInt64(s.chunk))
	}
	s.chunk = 0
}

func (s *exactSum) add(v int64) {
	if s.chunk > (1<<63-1)-v {
		s.flush()
	}
	s.chunk += v
}

// Solve sums ordered squared length gaps for links with equal destinations.
// The two bindings may differ, even when their row counts agree.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	// Exchanging the inputs gives a bijection preserving every squared gap.
	if len(left) > len(right) {
		left, right = right, left
	}
	if len(left) == 1 {
		key, size := left[0][1], left[0][2]
		var sum int64
		for i := range right {
			if right[i][1] == key {
				gap := right[i][2] - size
				sum += gap * gap
			}
		}
		return big.NewInt(sum)
	}

	lo, hi := left[0][1], left[0][1]
	same := len(left) == len(right)
	for i := range left {
		key := left[i][1]
		if key < lo {
			lo = key
		} else if key > hi {
			hi = key
		}
		if same && (key != right[i][1] || left[i][2] != right[i][2]) {
			same = false
		}
	}

	// For a compact key interval, direct addressing costs at most two
	// summaries per row. Sparse keys share a single backing array too.
	width := int(hi - lo + 1)
	var sparse map[int64]*moments
	if width > 2*len(left) {
		width = len(left)
		sparse = make(map[int64]*moments, width)
	}
	groups := make([]moments, width)
	var out exactSum
	for i := range left {
		key, x := left[i][1], left[i][2]
		var g *moments
		if sparse == nil {
			g = &groups[key-lo]
		} else {
			g = sparse[key]
			if g == nil {
				g = &groups[i]
				sparse[key] = g
			}
		}
		if same {
			// Count this row against earlier occurrences before inserting it.
			out.add(g.cost(x))
		}
		g.count++
		g.sum += x
		g.squares += x * x
	}
	if same {
		// Diagonal terms vanish. Each unordered pair has two orientations.
		out.flush()
		return out.large.Lsh(out.large, 1)
	}

	for i := range right {
		key := right[i][1]
		if key < lo || key > hi {
			continue
		}
		var g *moments
		if sparse == nil {
			g = &groups[key-lo]
		} else {
			g = sparse[key]
			if g == nil {
				continue
			}
		}
		out.add(g.cost(right[i][2]))
	}
	out.flush()
	return out.large
}
