// Package parser reads the bounded integer workflow format.
package parser

import (
	"bytes"
	"encoding/binary"
)

const (
	maxInput  = 16 << 20
	maxStates = 200000
	maxPairs  = 200000
	maxCost   = 1000000
	maxTicks  = 1000000000000000
)

type cursor struct {
	data []byte
	at   int
}

func space(b []byte, i int) int {
	for i < len(b) {
		switch b[i] {
		case ' ', '\n', '\r', '\t':
			i++
		default:
			return i
		}
	}
	return i
}

func (r *cursor) take(token byte) bool {
	i := r.at
	if i >= len(r.data) {
		return false
	}
	if r.data[i] != token {
		i = space(r.data, i)
		if i == len(r.data) || r.data[i] != token {
			return false
		}
	}
	r.at = i + 1
	return true
}

// two consumes adjacent punctuation together on compact input.
func (r *cursor) two(a, b byte) bool {
	i := r.at
	if i+1 < len(r.data) && r.data[i] == a && r.data[i+1] == b {
		r.at = i + 2
		return true
	}
	return r.take(a) && r.take(b)
}

// eight decodes a block of eight decimal digits, or reports a miss.
// The caller passes exactly eight available bytes. XOR removes the ASCII
// high nibble. After checking it, adding six cannot carry between bytes
// and sets bit four in exactly those bytes whose low nibble exceeds nine.
func eight(b []byte) int64 {
	x := binary.LittleEndian.Uint64(b) ^ 0x3030303030303030
	if x&0xf0f0f0f0f0f0f0f0 != 0 || (x+0x0606060606060606)&0x1010101010101010 != 0 {
		return -1
	}
	const byteMask = 0x00ff00ff00ff00ff
	const pairMask = 0x0000ffff0000ffff
	pairs := (x&byteMask)*10 + ((x >> 8) & byteMask)
	groups := (pairs&pairMask)*100 + ((pairs >> 16) & pairMask)
	return int64((groups&0xffff)*10000 + (groups >> 32))
}

// number reads one integer and the required following punctuation.
// The digit cap excludes the sign and is at most 16, so the unsigned
// magnitude fits in an int64 before the caller checks the field range.
func (r *cursor) number(end byte, width int) (int64, bool) {
	b, i := r.data, r.at
	if i >= len(b) {
		return 0, false
	}
	if b[i] <= ' ' {
		i = space(b, i)
		if i == len(b) {
			return 0, false
		}
	}
	negative := b[i] == '-'
	if negative {
		i++
		if i == len(b) {
			return 0, false
		}
	}
	digit := b[i] - '0'
	if digit > 9 {
		return 0, false
	}
	value := int64(digit)
	limit := min(i+width, len(b))
	i++
	// A leading zero must be the entire digit sequence, even after '-'.
	if digit != 0 {
		if limit-i >= 8 && b[i+7]-'0' <= 9 {
			if block := eight(b[i : i+8]); block >= 0 {
				value = value*100000000 + block
				i += 8
			}
		}
		for i < limit {
			d := b[i] - '0'
			if d > 9 {
				break
			}
			value = value*10 + int64(d)
			i++
		}
	}
	if i == len(b) {
		return 0, false
	}
	if b[i] != end {
		i = space(b, i)
		if i == len(b) || b[i] != end {
			return 0, false
		}
	}
	if negative {
		value = -value
	}
	r.at = i + 1
	return value, true
}

// Read accepts exactly [successors,costs,queries]. Every failed read
// discards all partial results. An empty query list is a non-nil slice.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	if len(data) < 12 || len(data) > maxInput {
		return nil, nil, nil, false
	}
	r := cursor{data: data}
	if !r.two('[', '[') {
		return nil, nil, nil, false
	}

	// A valid first array contains n-1 commas. Its length determines
	// the index bound before we store even the first successor.
	tail := data[r.at:]
	span := bytes.IndexByte(tail, ']')
	if span < 1 {
		return nil, nil, nil, false
	}
	n := bytes.Count(tail[:span], []byte{','}) + 1
	if n > maxStates || span < 2*n-1 || len(tail)-span < 2*n+7 {
		return nil, nil, nil, false
	}
	next := make([]int, n)
	for i := range next {
		end := byte(',')
		if i == n-1 {
			end = ']'
		}
		x, ok := r.number(end, 6)
		if !ok || x < 0 || x >= int64(n) {
			return nil, nil, nil, false
		}
		next[i] = int(x)
	}

	if !r.two(',', '[') || len(data)-r.at < 2*n+4 {
		return nil, nil, nil, false
	}
	cost := make([]int64, n)
	for i := range cost {
		end := byte(',')
		if i == n-1 {
			end = ']'
		}
		c, ok := r.number(end, 7)
		if !ok || c < -maxCost || c > maxCost {
			return nil, nil, nil, false
		}
		cost[i] = c
	}

	if !r.two(',', '[') {
		return nil, nil, nil, false
	}
	tail = data[r.at:]
	m := 0
	if len(tail) > 0 && tail[0] != ']' {
		m = bytes.Count(tail, []byte{'['})
	}
	// Each pair needs at least five bytes, plus separators and closers.
	if m > maxPairs || len(tail) < 6*m+1 || (m != 0 && !r.take('[')) {
		return nil, nil, nil, false
	}
	queries := make([][2]int64, m)
	for i := range queries {
		if i != 0 && !r.two(',', '[') {
			return nil, nil, nil, false
		}
		start, ok := r.number(',', 6)
		if !ok || start < 0 || start >= int64(n) {
			return nil, nil, nil, false
		}
		ticks, ok := r.number(']', 16)
		if !ok || ticks < 0 || ticks > maxTicks {
			return nil, nil, nil, false
		}
		queries[i] = [2]int64{start, ticks}
	}
	if !r.two(']', ']') || space(data, r.at) != len(data) {
		return nil, nil, nil, false
	}
	return next, cost, queries, true
}
