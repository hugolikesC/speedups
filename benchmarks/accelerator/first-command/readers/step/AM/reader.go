// Package parser reads a bounded integer state, schedule and tick count.
package parser

import "bytes"

const (
	maxBytes     = 128 << 10
	maxDimension = 16
	maxMatrices  = 16
	maxEntry     = 1_000_000
	maxTicks     = 1_000_000_000_000_000
	entryDigits  = 7
	tickDigits   = 16
)

type input struct {
	data []byte
	pos  int
}

func skip(data []byte, pos int) int {
	for pos < len(data) {
		switch data[pos] {
		case ' ', '\t', '\n', '\r':
			pos++
		default:
			return pos
		}
	}
	return pos
}

func (s *input) take(token byte) bool {
	i := skip(s.data, s.pos)
	if i == len(s.data) || s.data[i] != token {
		return false
	}
	s.pos = i + 1
	return true
}

func (s *input) two(a, b byte) bool {
	i := s.pos
	if i+1 < len(s.data) && s.data[i] == a && s.data[i+1] == b {
		s.pos += 2
		return true
	}
	return s.take(a) && s.take(b)
}

// integer returns the value and its terminating comma or closing bracket.
// A zero terminator signals failure. Only the two fixed digit limits above
// are used. Even the largest 16-digit magnitude fits into int64.
func (s *input) integer(width int) (int64, byte) {
	b, i := s.data, s.pos
	if i >= len(b) {
		return 0, 0
	}
	if b[i] <= ' ' {
		i = skip(b, i)
		if i == len(b) {
			return 0, 0
		}
	}
	negative := b[i] == '-'
	if negative {
		i++
		if i == len(b) {
			return 0, 0
		}
	}
	first := b[i] - '0'
	if first > 9 {
		return 0, 0
	}
	limit := min(i+width, len(b))
	magnitude := int64(first)
	i++
	// Zero, including -0, must be followed by punctuation or whitespace.
	if first != 0 {
		for i < limit {
			d := b[i] - '0'
			if d > 9 {
				break
			}
			magnitude = 10*magnitude + int64(d)
			i++
		}
	}
	if i < len(b) && b[i] <= ' ' {
		i = skip(b, i)
	}
	// Further digits also fail this test, before any further arithmetic.
	if i == len(b) || (b[i] != ',' && b[i] != ']') {
		return 0, 0
	}
	if negative {
		magnitude = -magnitude
	}
	s.pos = i + 1
	return magnitude, b[i]
}

func (s *input) row(dst []int64) bool {
	b := s.data
	for j := range dst {
		end := byte(',')
		if j == len(dst)-1 {
			end = ']'
		}
		// Compact matrices often have many zero or unit coefficients.
		// Only bypass the full reader after seeing the exact delimiter.
		i := s.pos
		if i+1 < len(b) && b[i+1] == end && b[i]-'0' <= 9 {
			dst[j] = int64(b[i] - '0')
			s.pos = i + 2
			continue
		}
		if i+2 < len(b) && b[i] == '-' && b[i+2] == end && b[i+1]-'0' <= 9 {
			dst[j] = -int64(b[i+1] - '0')
			s.pos = i + 3
			continue
		}
		v, sep := s.integer(entryDigits)
		if sep != end || v < -maxEntry || v > maxEntry {
			return false
		}
		dst[j] = v
	}
	return true
}

// Read validates the entire document. No partial result survives failure.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	if len(data) < 17 || len(data) > maxBytes {
		return nil, nil, 0, false
	}
	s := input{data: data}
	if !s.two('[', '[') {
		return nil, nil, 0, false
	}
	var initial [maxDimension]int64
	d := 0
	for {
		if d == len(initial) {
			return nil, nil, 0, false
		}
		value, sep := s.integer(entryDigits)
		if sep == 0 || value < -maxEntry || value > maxEntry {
			return nil, nil, 0, false
		}
		initial[d] = value
		d++
		if sep == ']' {
			break
		}
	}
	if !s.two(',', '[') {
		return nil, nil, 0, false
	}

	// Each matrix adds one opening bracket for itself and d for its rows.
	// Including separators and the final ],0], the shortest remaining
	// valid text has 2*m*(d+1)^2 + 3 bytes. Counts alone do not validate it.
	rest := data[s.pos:]
	width := d + 1
	opens := bytes.Count(rest, []byte{'['})
	if opens < width || opens > maxMatrices*width || opens%width != 0 ||
		len(rest) < 2*opens*width+3 {
		return nil, nil, 0, false
	}
	m := opens / width
	values := make([]int64, d+m*d*width)
	rows := make([][]int64, m*d)
	schedule := make([][][]int64, m)
	state := values[:d:d]
	copy(state, initial[:d])
	values = values[d:]

	for matrix := range schedule {
		if (matrix != 0 && !s.take(',')) || !s.two('[', '[') {
			return nil, nil, 0, false
		}
		block := rows[:d:d]
		rows = rows[d:]
		schedule[matrix] = block
		for j := range block {
			if j != 0 && !s.two(',', '[') {
				return nil, nil, 0, false
			}
			row := values[:width:width]
			if !s.row(row) {
				return nil, nil, 0, false
			}
			block[j] = row
			values = values[width:]
		}
		if !s.take(']') {
			return nil, nil, 0, false
		}
	}
	if !s.two(']', ',') {
		return nil, nil, 0, false
	}
	ticks, sep := s.integer(tickDigits)
	if sep != ']' || ticks < 0 || ticks > maxTicks || skip(data, s.pos) != len(data) {
		return nil, nil, 0, false
	}
	return state, schedule, ticks, true
}
