// Package parser reads bounded affine schedules from JSON bytes.
package parser

import "bytes"

const (
	maxBytes     = 128 << 10
	maxDimension = 16
	maxMatrices  = 16
	maxEntry     = 1_000_000
	maxTicks     = 1_000_000_000_000_000
)

type scanner struct {
	data []byte
	pos  int
}

func spaces(data []byte, i int) int {
	for i < len(data) {
		switch data[i] {
		case ' ', '\n', '\r', '\t':
			i++
		default:
			return i
		}
	}
	return i
}

func (s *scanner) take(want byte) bool {
	data, i := s.data, s.pos
	if i < len(data) && data[i] <= ' ' {
		i = spaces(data, i)
	}
	if i == len(data) || data[i] != want {
		return false
	}
	s.pos = i + 1
	return true
}

// open accepts the separator and opening bracket of a matrix or row.
func (s *scanner) open(index int) bool {
	if index != 0 {
		i := s.pos
		if i+1 < len(s.data) && s.data[i] == ',' && s.data[i+1] == '[' {
			s.pos = i + 2
			return true
		}
		if !s.take(',') {
			return false
		}
	}
	return s.take('[')
}

// number consumes a signed integer and its required trailing punctuation.
func (s *scanner) number(limit int64, want byte) (int64, bool) {
	data, i := s.data, s.pos
	if i < len(data) && data[i] <= ' ' {
		i = spaces(data, i)
	}
	if i == len(data) {
		return 0, false
	}
	minus := data[i] == '-'
	if minus {
		i++
		if i == len(data) {
			return 0, false
		}
	}
	d := data[i] - '0'
	if d > 9 {
		return 0, false
	}
	v := int64(d)
	i++
	// A first zero ends the token. The delimiter check rejects more digits.
	if d != 0 {
		for i < len(data) {
			d = data[i] - '0'
			if d > 9 {
				break
			}
			// Before each multiplication v <= 10^15, so even the first
			// disallowed prefix fits in int64 regardless of token length.
			v = 10*v + int64(d)
			if v > limit {
				return 0, false
			}
			i++
		}
	}
	if i < len(data) && data[i] <= ' ' {
		i = spaces(data, i)
	}
	if i == len(data) || data[i] != want {
		return 0, false
	}
	s.pos = i + 1
	if minus {
		v = -v
	}
	return v, true
}

// vector starts after '[' and consumes exactly len(out) entries and ']'.
func (s *scanner) vector(out []int64) bool {
	data := s.data
	for j := range out {
		want := byte(',')
		if j+1 == len(out) {
			want = ']'
		}
		i := s.pos
		if i+1 >= len(data) {
			return false
		}
		// Common compact coefficients followed by a comma or close.
		if d := data[i] - '0'; d <= 9 && data[i+1] == want {
			out[j] = int64(d)
			s.pos = i + 2
			continue
		}
		if data[i] == '-' && i+2 < len(data) && data[i+2] == want {
			if d := data[i+1] - '0'; d <= 9 {
				out[j] = -int64(d)
				s.pos = i + 3
				continue
			}
		}
		v, ok := s.number(maxEntry, want)
		if !ok {
			return false
		}
		out[j] = v
	}
	return true
}

// Read returns the state, ordered matrices, tick count and success flag.
// Invalid input always returns nil, nil, 0, false.
func Read(data []byte) ([]int64, [][][]int64, int64, bool) {
	if len(data) < 17 || len(data) > maxBytes {
		return nil, nil, 0, false
	}
	s := scanner{data: data}
	if !s.take('[') || !s.take('[') {
		return nil, nil, 0, false
	}

	// Count dimensions without copying the input or trusting its structure.
	// After the state there is one schedule opener, then d+1 per matrix.
	rest := data[s.pos:]
	closeAt := bytes.IndexByte(rest, ']')
	if closeAt < 1 {
		return nil, nil, 0, false
	}
	d := bytes.Count(rest[:closeAt], []byte{','}) + 1
	if d > maxDimension || closeAt < 2*d-1 {
		return nil, nil, 0, false
	}
	suffix := rest[closeAt+1:]
	opens := bytes.Count(suffix, []byte{'['}) - 1
	width := d + 1
	if opens < width || opens > maxMatrices*width || opens%width != 0 {
		return nil, nil, 0, false
	}
	m := opens / width
	// Each matrix and its separator need at least 2*(d+1)^2 bytes.
	if len(suffix) < 2*m*width*width+5 {
		return nil, nil, 0, false
	}

	values := make([]int64, d+m*d*width)
	state := values[:d:d]
	if !s.vector(state) || !s.take(',') || !s.take('[') {
		return nil, nil, 0, false
	}
	rows := make([][]int64, m*d)
	schedule := make([][][]int64, m)
	offset := d
	for k := range schedule {
		if !s.open(k) {
			return nil, nil, 0, false
		}
		block := rows[k*d : (k+1)*d : (k+1)*d]
		schedule[k] = block
		for j := range block {
			if !s.open(j) {
				return nil, nil, 0, false
			}
			end := offset + width
			row := values[offset:end:end]
			if !s.vector(row) {
				return nil, nil, 0, false
			}
			block[j] = row
			offset = end
		}
		if !s.take(']') {
			return nil, nil, 0, false
		}
	}
	if !s.take(']') || !s.take(',') {
		return nil, nil, 0, false
	}
	ticks, ok := s.number(maxTicks, ']')
	if !ok || ticks < 0 || spaces(data, s.pos) != len(data) {
		return nil, nil, 0, false
	}
	return state, schedule, ticks, true
}
