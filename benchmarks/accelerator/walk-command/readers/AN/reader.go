// Package parser reads one bounded workflow from JSON.
package parser

import "bytes"

const (
	maxItems        = 200_000
	maxBytes        = 16 << 20
	maxTicks        = 1_000_000_000_000_000
	badNumber int64 = 1 << 60 // larger than every field and any 16-digit token
)

type reader struct{ rest []byte }

func skipSpace(s []byte) []byte {
	for len(s) > 0 {
		switch s[0] {
		case ' ', '\t', '\r', '\n':
			s = s[1:]
		default:
			return s
		}
	}
	return s
}

func (r *reader) take(want byte) bool {
	s := r.rest
	if len(s) > 0 && s[0] <= ' ' {
		s = skipSpace(s)
	}
	if len(s) == 0 || s[0] != want {
		return false
	}
	r.rest = s[1:]
	return true
}

// field consumes the integer and its required following delimiter.
// Every caller checks its own range, which excludes badNumber.
func (r *reader) field(delimiter byte) int64 {
	s := r.rest
	if len(s) > 0 && s[0] <= ' ' {
		s = skipSpace(s)
	}
	if len(s) < 2 {
		return badNumber
	}
	neg := s[0] == '-'
	if neg {
		s = s[1:]
	}
	first := s[0] - '0'
	if first > 9 {
		return badNumber
	}
	value := int64(first)
	i := 1
	if first != 0 {
		// The largest possible accumulator is 10^16 - 1, below MaxInt64.
		digits := s[:min(len(s), 16)]
		for i < len(digits) {
			d := digits[i] - '0'
			if d > 9 {
				break
			}
			value = 10*value + int64(d)
			i++
		}
	}
	// A second digit after zero, or a seventeenth digit, cannot be a delimiter.
	s = s[i:]
	if len(s) > 0 && s[0] <= ' ' {
		s = skipSpace(s)
	}
	if len(s) == 0 || s[0] != delimiter {
		return badNumber
	}
	r.rest = s[1:]
	if neg {
		return -value
	}
	return value
}

// Read returns three nil slices and false for malformed or out-of-range data.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	r := reader{rest: data}
	if len(data) < 12 || len(data) > maxBytes || !r.take('[') || !r.take('[') {
		return nil, nil, nil, false
	}
	// Counts determine exact allocation sizes only. The parser verifies every
	// token and the minimum space for the other two arrays independently.
	end := bytes.IndexByte(r.rest, ']')
	if end < 1 {
		return nil, nil, nil, false
	}
	n := 1 + bytes.Count(r.rest[:end], []byte{','})
	if n > maxItems || end < 2*n-1 || len(r.rest)-end-1 < 2*n+6 {
		return nil, nil, nil, false
	}
	next := make([]int, n)
	for i := range next {
		delim := byte(',')
		if i == n-1 {
			delim = ']'
		}
		v := r.field(delim)
		if v < 0 || v >= int64(n) {
			return nil, nil, nil, false
		}
		next[i] = int(v)
	}
	if !r.take(',') || !r.take('[') {
		return nil, nil, nil, false
	}
	cost := make([]int64, n)
	for i := range cost {
		delim := byte(',')
		if i == n-1 {
			delim = ']'
		}
		v := r.field(delim)
		if v < -1_000_000 || v > 1_000_000 {
			return nil, nil, nil, false
		}
		cost[i] = v
	}
	if !r.take(',') || !r.take('[') {
		return nil, nil, nil, false
	}
	m := bytes.Count(r.rest, []byte{'['})
	if m > maxItems || len(r.rest) < 6*m+1 {
		return nil, nil, nil, false
	}
	queries := make([][2]int64, m)
	for i := range queries {
		if (i > 0 && !r.take(',')) || !r.take('[') {
			return nil, nil, nil, false
		}
		start := r.field(',')
		if start < 0 || start >= int64(n) {
			return nil, nil, nil, false
		}
		ticks := r.field(']')
		if ticks < 0 || ticks > maxTicks {
			return nil, nil, nil, false
		}
		queries[i] = [2]int64{start, ticks}
	}
	if !r.take(']') || !r.take(']') || len(skipSpace(r.rest)) != 0 {
		return nil, nil, nil, false
	}
	return next, cost, queries, true
}
