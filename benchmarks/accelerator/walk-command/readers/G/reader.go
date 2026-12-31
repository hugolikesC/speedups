package parser

const (
	maxCountG  = 200_000
	maxTicksG  = 1_000_000_000_000_000
	badNumberG = 1 << 60
)

type scannerG struct {
	data []byte
	i    int
}

// Return one non-whitespace byte, or -1 only at the actual end.
// In particular a trailing NUL must not look like the end of input.
func (s *scannerG) token() int {
	for s.i < len(s.data) {
		c := s.data[s.i]
		s.i++
		if c > ' ' || (c != ' ' && c != '\t' && c != '\n' && c != '\r') {
			return int(c)
		}
	}
	return -1
}

// width is 6, 7 or 16. All possible magnitudes fit in int64 before the
// field-specific range check. A digit after zero or beyond the permitted
// width stays in the input and fails the required punctuation check.
func (s *scannerG) integer(width int) int64 {
	c := s.token()
	minus := c == '-'
	if minus {
		if s.i == len(s.data) {
			return badNumberG
		}
		c = int(s.data[s.i])
		s.i++
	}
	if uint(c-'0') > 9 {
		return badNumberG
	}
	if c == '0' {
		return 0
	}
	v := int64(c - '0')
	i := s.i
	end := min(len(s.data), i+width-1)
	for i < end {
		d := s.data[i] - '0'
		if d > 9 {
			break
		}
		v = 10*v + int64(d)
		i++
	}
	s.i = i
	if minus {
		return -v
	}
	return v
}

// Unknown-length lists start small. Call only when the slice is full and
// the validated count can still grow. Keep capacity within the format.
func expandG[T any](a []T, ceiling int) []T {
	out := make([]T, len(a), min(4*len(a), ceiling))
	copy(out, a)
	return out
}

func (s *scannerG) successors() []int {
	// Each state requires two numbers and, after the first, two commas.
	ceiling := min(maxCountG, (len(s.data)-8)/4)
	next := make([]int, 0, min(64, ceiling))
	highest := 0
	for {
		v := s.integer(6)
		if uint64(v) >= uint64(ceiling) || len(next) == ceiling {
			return nil
		}
		if len(next) == cap(next) {
			next = expandG(next, ceiling)
		}
		x := int(v)
		highest = max(highest, x)
		next = append(next, x)
		switch s.token() {
		case ']':
			if highest >= len(next) {
				return nil
			}
			return next
		case ',':
		default:
			return nil
		}
	}
}

func (s *scannerG) pairs(n int) [][2]int64 {
	open := s.token()
	if open == ']' {
		return [][2]int64{}
	}
	if open != '[' {
		return nil
	}
	// After the first opening bracket at least six bytes remain per
	// pair including both closing brackets at the end of the document.
	ceiling := min(maxCountG, (len(s.data)-s.i)/6)
	if ceiling == 0 {
		return nil
	}
	q := make([][2]int64, 0, min(64, ceiling))
	for {
		if len(q) == ceiling {
			return nil
		}
		start := s.integer(6)
		if uint64(start) >= uint64(n) || s.token() != ',' {
			return nil
		}
		ticks := s.integer(16)
		if uint64(ticks) > maxTicksG || s.token() != ']' {
			return nil
		}
		if len(q) == cap(q) {
			room := len(q) + 1 + (len(s.data)-s.i)/6
			q = expandG(q, min(ceiling, room))
		}
		q = append(q, [2]int64{start, ticks})
		sep := s.token()
		if sep == ']' {
			return q
		}
		if sep != ',' || s.token() != '[' {
			return nil
		}
	}
}

// Read checks the complete three-array workflow document in one pass.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	if len(data) < 12 || len(data) > 16<<20 {
		return nil, nil, nil, false
	}
	s := scannerG{data: data}
	if s.token() != '[' || s.token() != '[' {
		return nil, nil, nil, false
	}
	next := s.successors()
	if next == nil || s.token() != ',' || s.token() != '[' {
		return nil, nil, nil, false
	}
	n := len(next)
	if len(data)-s.i < 2*n+4 {
		return nil, nil, nil, false
	}
	cost := make([]int64, n)
	for i := range cost {
		if i > 0 && s.token() != ',' {
			return nil, nil, nil, false
		}
		v := s.integer(7)
		if v < -1_000_000 || v > 1_000_000 {
			return nil, nil, nil, false
		}
		cost[i] = v
	}
	if s.token() != ']' || s.token() != ',' || s.token() != '[' {
		return nil, nil, nil, false
	}
	q := s.pairs(n)
	if q == nil || s.token() != ']' || s.token() != -1 {
		return nil, nil, nil, false
	}
	return next, cost, q, true
}
