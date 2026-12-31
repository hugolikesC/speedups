// Package parser reads the three numeric arrays of a deterministic workflow.
package parser

import (
	"bytes"
	"encoding/binary"
	"math/bits"
)

const (
	maxRows  = 200_000
	maxInput = 16 << 20
	maxTicks = 1_000_000_000_000_000
)

// All readers leave a suffix of the original input. A nil suffix signals
// failure. The empty suffix of a successfully consumed token is nonnil.
func space(s []byte) []byte {
	for len(s) != 0 {
		switch s[0] {
		case ' ', '\t', '\r', '\n':
			s = s[1:]
		default:
			return s
		}
	}
	return s
}

func token(s []byte, want byte) []byte {
	if len(s) != 0 && s[0] == want {
		return s[1:]
	}
	s = space(s)
	if len(s) == 0 || s[0] != want {
		return nil
	}
	return s[1:]
}

// The same boundary separates the three outer arrays and adjacent pairs.
func between(s []byte) []byte {
	if len(s) >= 3 && s[0] == ']' && s[1] == ',' && s[2] == '[' {
		return s[3:]
	}
	return token(token(token(s, ']'), ','), '[')
}

func negativeZero(s []byte) []byte {
	if len(s) >= 2 && s[0] == '-' && s[1] == '0' {
		return s[2:]
	}
	return nil
}

// Both a successor and a query start must fit in six decimal digits.
// A leading zero ends the token immediately. The caller then requires
// punctuation, which also rejects extra digits beyond the width cap.
func state(s []byte, n int) (int, []byte) {
	s = space(s)
	if len(s) == 0 {
		return 0, nil
	}
	v := int(s[0] - '0')
	if v > 9 {
		return 0, negativeZero(s)
	}
	if v == 0 {
		return 0, s[1:]
	}
	i := 1
	for i < min(len(s), 6) {
		d := s[i] - '0'
		if d > 9 {
			break
		}
		v = v*10 + int(d)
		i++
	}
	if v >= n {
		return 0, nil
	}
	return v, s[i:]
}

// The sign must be immediately adjacent to the first digit. Seven
// magnitude digits fit in int even on a 32-bit target.
func signedCost(s []byte) (int64, []byte) {
	s = space(s)
	neg := len(s) != 0 && s[0] == '-'
	if neg {
		s = s[1:]
	}
	if len(s) == 0 {
		return 0, nil
	}
	v := int(s[0] - '0')
	if v > 9 {
		return 0, nil
	}
	if v == 0 {
		return 0, s[1:]
	}
	i := 1
	for i < min(len(s), 7) {
		d := s[i] - '0'
		if d > 9 {
			break
		}
		v = v*10 + int(d)
		i++
	}
	if v > 1_000_000 {
		return 0, nil
	}
	if neg {
		v = -v
	}
	return int64(v), s[i:]
}

// Each nondecimal byte contributes at least one set bit in its own lane.
// A low nibble above nine carries into bit four on adding six. Even the
// largest low nibble plus six cannot carry into the adjacent lane.
func nonDigits(x uint64) uint64 {
	const low = 0x0f0f0f0f0f0f0f0f
	high := (x ^ 0x3030303030303030) &^ low
	return high | ((x&low)+0x0606060606060606)&0x1010101010101010
}

// Reduce eight verified digits in little-endian byte order to pairs,
// then groups of four. Zero bits can pad an absent leading digit.
func decimal8(x uint64) int64 {
	x &= 0x0f0f0f0f0f0f0f0f
	x = (x*10 + x>>8) & 0x00ff00ff00ff00ff
	x = (x*100 + x>>16) & 0x0000ffff0000ffff
	return int64(x&0xffff)*10_000 + int64(x>>32)
}

func ticks(s []byte) (int64, []byte) {
	s = space(s)
	if len(s) == 0 {
		return 0, nil
	}
	d := s[0] - '0'
	if d > 9 {
		return 0, negativeZero(s)
	}
	if d == 0 || len(s) == 1 || s[1]-'0' > 9 {
		return int64(d), s[1:]
	}
	if len(s) < 16 {
		// Even fifteen nines are below the tick limit.
		v := int64(d)
		i := 1
		for i < len(s) && s[i]-'0' <= 9 {
			v = v*10 + int64(s[i]-'0')
			i++
		}
		return v, s[i:]
	}

	first := binary.LittleEndian.Uint64(s)
	if bad := nonDigits(first); bad != 0 {
		k := bits.TrailingZeros64(bad) / 8
		return decimal8(first << (8 * (8 - k))), s[k:]
	}
	second := binary.LittleEndian.Uint64(s[8:])
	k := bits.TrailingZeros64(nonDigits(second)) / 8
	// Exactly 8+k leading digits are known. The last eight start at k.
	// The left shift drops all but the first k digits of the first word.
	hi := decimal8(first << (8 * (8 - k)))
	lo := decimal8(binary.LittleEndian.Uint64(s[k:]))
	v := hi*100_000_000 + lo
	if v > maxTicks {
		return 0, nil
	}
	return v, s[8+k:]
}

// Read accepts only [successors, costs, [[start, ticks], ...]]. The two
// structural counts size the results. Every token is checked separately.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	if len(data) < 12 || len(data) > maxInput {
		return nil, nil, nil, false
	}
	s := token(token(data, '['), '[')
	end := bytes.IndexByte(s, ']')
	if end < 1 {
		return nil, nil, nil, false
	}
	n := 1
	if end >= 3 { // Two single-digit states need at least three bytes.
		n += bytes.Count(s[:end], []byte{','})
	}
	// Even one-digit entries need n digits and n-1 separators. From
	// the closing bracket onward, costs and outer syntax need 2n+7 bytes.
	if n > maxRows || end < 2*n-1 || len(s)-end < 2*n+7 {
		return nil, nil, nil, false
	}
	next := make([]int, n)
	for i := range next {
		if i != 0 {
			s = token(s, ',')
		}
		next[i], s = state(s, n)
		if s == nil {
			return nil, nil, nil, false
		}
	}
	s = between(s)
	if s == nil {
		return nil, nil, nil, false
	}
	cost := make([]int64, n)
	for i := range cost {
		if i != 0 {
			s = token(s, ',')
		}
		cost[i], s = signedCost(s)
		if s == nil {
			return nil, nil, nil, false
		}
	}
	s = space(between(s))
	if len(s) < 2 || (s[0] != ']' && s[0] != '[') {
		return nil, nil, nil, false
	}
	m := 0
	if s[0] == '[' {
		m = 1
		if len(s) >= 13 { // Two pairs and closing brackets require thirteen bytes.
			m = bytes.Count(s, []byte{'['})
		}
		if m > maxRows || len(s) < 6*m+1 {
			return nil, nil, nil, false
		}
		s = s[1:]
	}
	queries := make([][2]int64, m)
	for i := range queries {
		if i != 0 {
			s = between(s)
		}
		var start int
		start, s = state(s, n)
		s = token(s, ',')
		var t int64
		t, s = ticks(s)
		if s == nil {
			return nil, nil, nil, false
		}
		queries[i] = [2]int64{int64(start), t}
	}
	if m != 0 {
		s = token(s, ']')
	}
	s = token(token(s, ']'), ']')
	if s == nil || len(space(s)) != 0 {
		return nil, nil, nil, false
	}
	return next, cost, queries, true
}
