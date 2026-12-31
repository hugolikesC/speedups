package parser

import "bytes"

const (
	maxBytes = 16 << 20
	maxCount = 200_000
	maxCost  = 1_000_000
	maxSteps = 1_000_000_000_000_000
)

type cursor struct {
	data []byte
	pos  int
}

// Return the next non-whitespace byte, or -1 only at the actual end.
// Keeping EOF separate from every byte also rejects embedded NULs.
func (r *cursor) token() int {
	for r.pos < len(r.data) {
		b := r.data[r.pos]
		r.pos++
		switch b {
		case ' ', '\t', '\r', '\n':
			continue
		}
		return int(b)
	}
	return -1
}

func (r *cursor) number(limit int64, signed bool) (int64, bool) {
	first := r.token()
	negative := first == '-'
	if negative {
		// No whitespace is permitted between the sign and the digits.
		if r.pos == len(r.data) {
			return 0, false
		}
		first = int(r.data[r.pos])
		r.pos++
	}
	if first < '0' || first > '9' {
		return 0, false
	}
	if first == '0' {
		// Permit -0 even in unsigned fields, but no following digit.
		return 0, r.pos == len(r.data) || r.data[r.pos]-'0' > 9
	}
	if negative && !signed {
		return 0, false
	}
	value := int64(first - '0')
	if value > limit {
		return 0, false
	}
	i := r.pos
	for i < len(r.data) {
		digit := r.data[i] - '0'
		if digit > 9 {
			break
		}
		// The preceding value is at most limit <= 10^15. Therefore
		// multiplication and addition fit in int64 before the next check.
		value = value*10 + int64(digit)
		if value > limit {
			return 0, false
		}
		i++
	}
	r.pos = i
	if negative {
		value = -value
	}
	return value, true
}

// The opening bracket and the first successor have already been read.
// A single state needs no temporary slice. Its sole successor must be zero.
func (r *cursor) successors(first int64) ([]int, int, bool) {
	switch r.token() {
	case ']':
		return nil, 1, first == 0
	case ',':
	default:
		return nil, 0, false
	}
	rest := r.data[r.pos:]
	stop := bytes.IndexByte(rest, ']')
	if stop < 1 {
		return nil, 0, false
	}
	n := 2 + bytes.Count(rest[:stop], []byte{','})
	// Minimum encoding sizes for the remaining successors and for
	// the closing bracket followed by costs and an empty query list.
	if n > maxCount || first >= int64(n) || stop < 2*(n-1)-1 || len(rest)-stop < 2*n+7 {
		return nil, 0, false
	}
	out := make([]int, n)
	out[0] = int(first)
	last := int64(n - 1)
	for i := 1; i < n; i++ {
		v, ok := r.number(last, false)
		if !ok {
			return nil, 0, false
		}
		out[i] = int(v)
		if i+1 < n && r.token() != ',' {
			return nil, 0, false
		}
	}
	if r.token() != ']' {
		return nil, 0, false
	}
	return out, n, true
}

// Called after the opening bracket of one pair.
func (r *cursor) pair(last int64) ([2]int64, bool) {
	start, ok := r.number(last, false)
	if !ok || r.token() != ',' {
		return [2]int64{}, false
	}
	ticks, ok := r.number(maxSteps, false)
	if !ok || r.token() != ']' {
		return [2]int64{}, false
	}
	return [2]int64{start, ticks}, true
}

func (r *cursor) finished() bool {
	return r.token() == ']' && r.token() == -1
}

// Read the query list and verify the closing outer bracket and suffix.
func (r *cursor) queries(last int64) ([][2]int64, bool) {
	switch r.token() {
	case ']':
		if !r.finished() {
			return nil, false
		}
		return [][2]int64{}, true
	case '[':
	default:
		return nil, false
	}
	first, ok := r.pair(last)
	if !ok {
		return nil, false
	}
	switch r.token() {
	case ']':
		if !r.finished() {
			return nil, false
		}
		return [][2]int64{first}, true
	case ',':
	default:
		return nil, false
	}

	rest := r.data[r.pos:]
	m := 1 + bytes.Count(rest, []byte{'['})
	// Each remaining pair needs five bytes, plus separators and two
	// final brackets. The count is only a sizing hint until validation.
	if m < 2 || m > maxCount || len(rest) < 6*(m-1)+1 {
		return nil, false
	}
	out := make([][2]int64, m)
	out[0] = first
	for i := 1; i < m; i++ {
		if r.token() != '[' {
			return nil, false
		}
		q, ok := r.pair(last)
		if !ok {
			return nil, false
		}
		out[i] = q
		if i+1 < m && r.token() != ',' {
			return nil, false
		}
	}
	if r.token() != ']' || !r.finished() {
		return nil, false
	}
	return out, true
}

// Read decodes one complete workflow request. It never writes to data.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	if len(data) < 12 || len(data) > maxBytes {
		return nil, nil, nil, false
	}
	r := cursor{data: data}
	if r.token() != '[' || r.token() != '[' {
		return nil, nil, nil, false
	}
	first, ok := r.number(maxCount-1, false)
	if !ok {
		return nil, nil, nil, false
	}
	next, n, ok := r.successors(first)
	if !ok || r.token() != ',' || r.token() != '[' {
		return nil, nil, nil, false
	}
	head, ok := r.number(maxCost, true)
	if !ok {
		return nil, nil, nil, false
	}
	var costs []int64
	if n > 1 {
		costs = make([]int64, n)
		costs[0] = head
		for i := 1; i < n; i++ {
			if r.token() != ',' {
				return nil, nil, nil, false
			}
			v, valid := r.number(maxCost, true)
			if !valid {
				return nil, nil, nil, false
			}
			costs[i] = v
		}
	}
	if r.token() != ']' || r.token() != ',' || r.token() != '[' {
		return nil, nil, nil, false
	}
	requests, ok := r.queries(int64(n - 1))
	if !ok {
		return nil, nil, nil, false
	}
	if n == 1 {
		return []int{0}, []int64{head}, requests, true
	}
	return next, costs, requests, true
}
