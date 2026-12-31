// Package parser reads the bounded array format for workflow totals.
package parser

import "bytes"

const (
	maxItems       = 200000
	maxBytes       = 16 << 20
	maxSteps int64 = 1000000000000000
	invalid  int64 = -1 << 60 // outside every field's allowed interval
)

type scanner struct {
	data []byte
	at   int
}

// take consumes one non-whitespace byte. Neither NUL nor end of input
// can match any punctuation or the first digit of a number.
func (s *scanner) take() byte {
	for s.at < len(s.data) {
		b := s.data[s.at]
		s.at++
		switch b {
		case ' ', '\n', '\r', '\t':
			continue
		}
		return b
	}
	return 0
}

// number consumes at most one zero or sixteen digits starting with a
// nonzero digit. Every caller then requires a comma or a closing bracket.
// A further digit therefore fails that check, even after a valid prefix.
func (s *scanner) number() int64 {
	b := s.take()
	neg := b == '-'
	if neg {
		if s.at == len(s.data) {
			return invalid
		}
		b = s.data[s.at] // a sign must touch its digit
		s.at++
	}
	first := b - '0'
	if first > 9 {
		return invalid
	}
	if first == 0 {
		return 0 // includes -0
	}
	value := int64(first)
	i := s.at
	// After the first digit consume at most fifteen others. Every
	// intermediate is then below 10^16, safely inside signed int64.
	end := min(len(s.data), i+15)
	for _, c := range s.data[i:end] {
		digit := c - '0'
		if digit > 9 {
			break
		}
		value = value*10 + int64(digit)
		i++
	}
	s.at = i
	if neg {
		return -value
	}
	return value
}

// All successors are checked against the eventual state count together.
// A forward reference is legal even in the very first position.
func (s *scanner) successors() []int {
	out := make([]int, 0, 8)
	highest := 0
	for {
		v := s.number()
		if v < 0 || v >= maxItems {
			return nil
		}
		highest = max(highest, int(v))
		out = append(out, int(v))
		sep := s.take()
		if sep == ']' {
			if highest >= len(out) {
				return nil
			}
			return out
		}
		if sep != ',' || len(out) == maxItems {
			return nil
		}
		if len(out) == cap(out) {
			// Only long lists need a capacity scan. Count separators in
			// the remaining flat list and validate every token as usual.
			rest := s.data[s.at:]
			end := bytes.IndexByte(rest, ']')
			if end < 1 {
				return nil
			}
			more := 1 + bytes.Count(rest[:end], []byte{','})
			count := len(out) + more
			// Even one-digit successors take 2*more-1 bytes. The
			// remaining costs and empty query array take 2*count+6.
			if count > maxItems || end < 2*more-1 || len(rest)-end-1 < 2*count+6 {
				return nil
			}
			grown := make([]int, len(out), count)
			copy(grown, out)
			out = grown
		}
	}
}

// The opening bracket of the query array has already been consumed.
func (s *scanner) pairs(n int) [][2]int64 {
	switch s.take() {
	case ']':
		return [][2]int64{}
	case '[':
		// The first pair is open.
	default:
		return nil
	}
	rest := s.data[s.at:]
	count := 1 + bytes.Count(rest, []byte{'['})
	// Six remaining bytes per pair even at the minimum legal size.
	if count > maxItems || len(rest) < 6*count {
		return nil
	}
	out := make([][2]int64, count)
	for i := range out {
		if i != 0 && (s.take() != ',' || s.take() != '[') {
			return nil
		}
		start := s.number()
		if start < 0 || start >= int64(n) || s.take() != ',' {
			return nil
		}
		ticks := s.number()
		if ticks < 0 || ticks > maxSteps || s.take() != ']' {
			return nil
		}
		out[i] = [2]int64{start, ticks}
	}
	if s.take() != ']' {
		return nil
	}
	return out
}

// Read accepts exactly a successor list, a cost list and a list of pairs.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	if len(data) < 12 || len(data) > maxBytes {
		return nil, nil, nil, false
	}
	s := scanner{data: data}
	if s.take() != '[' || s.take() != '[' {
		return nil, nil, nil, false
	}
	next := s.successors()
	if next == nil || s.take() != ',' || s.take() != '[' || len(data)-s.at < 2*len(next)+4 {
		return nil, nil, nil, false
	}
	cost := make([]int64, len(next))
	for i := range cost {
		if i != 0 && s.take() != ',' {
			return nil, nil, nil, false
		}
		v := s.number()
		if v < -1000000 || v > 1000000 {
			return nil, nil, nil, false
		}
		cost[i] = v
	}
	if s.take() != ']' || s.take() != ',' || s.take() != '[' {
		return nil, nil, nil, false
	}
	queries := s.pairs(len(next))
	if queries == nil || s.take() != ']' {
		return nil, nil, nil, false
	}
	for _, c := range data[s.at:] {
		switch c {
		case ' ', '\n', '\r', '\t':
		default:
			return nil, nil, nil, false
		}
	}
	return next, cost, queries, true
}
