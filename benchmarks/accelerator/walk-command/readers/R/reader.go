package parser

import (
	"bytes"
	"encoding/binary"
	"math/bits"
)

const (
	maxSize  = 16 << 20
	maxCount = 200000
	maxTicks = 1_000_000_000_000_000
	badSmall = 10_000_000
)

type cursor struct {
	rest []byte
}

func trim(b []byte) []byte {
	for len(b) != 0 {
		switch b[0] {
		case ' ', '\t', '\n', '\r':
			b = b[1:]
		default:
			return b
		}
	}
	return b
}

func (r *cursor) take(ch byte) bool {
	b := r.rest
	if len(b) > 0 && b[0] <= ' ' {
		b = trim(b)
	}
	if len(b) == 0 || b[0] != ch {
		return false
	}
	r.rest = b[1:]
	return true
}

// The caller bounds the result and requires punctuation immediately after
// optional whitespace. Any extra digit after zero or seven digits thus fails.
func (r *cursor) small() int {
	b := trim(r.rest)
	neg := len(b) != 0 && b[0] == '-'
	if neg {
		b = b[1:]
	}
	if len(b) == 0 || b[0]-'0' > 9 {
		return badSmall
	}
	v, i := int(b[0]-'0'), 1
	if v != 0 {
		for end := min(len(b), 7); i < end; i++ {
			d := b[i] - '0'
			if d > 9 {
				break
			}
			v = v*10 + int(d)
		}
	}
	r.rest = b[i:]
	if neg {
		return -v
	}
	return v
}

const zeros uint64 = 0x3030303030303030

// The first non-digit sets its byte's high bit. Earlier digit bytes cause
// neither borrow nor carry, so later bytes cannot affect that first flag.
func flags(w uint64) uint64 {
	return ((w - zeros) | (w + 0x4646464646464646)) & 0x8080808080808080
}

// Eight numeric bytes in little-endian order. Combine pairs, then groups
// of four. Intermediate fields top out at 99 and 9999 respectively.
func eight(w uint64) uint64 {
	w = (10*w + (w >> 8)) & 0x00ff00ff00ff00ff
	w = (100*w + (w >> 16)) & 0x0000ffff0000ffff
	return (w&0xffffffff)*10000 + (w >> 32)
}

// Only the duration field takes the long path. A negative result is invalid.
func (r *cursor) ticks() int64 {
	b := trim(r.rest)
	if len(b) == 0 {
		return -1
	}
	if b[0] == '-' {
		if len(b) < 2 || b[1] != '0' {
			return -1
		}
		r.rest = b[2:]
		return 0
	}
	first := b[0] - '0'
	if first > 9 {
		return -1
	}
	if first == 0 {
		r.rest = b[1:]
		return 0
	}
	if len(b) >= 16 && b[3]-'0' <= 9 && b[7]-'0' <= 9 {
		head := binary.LittleEndian.Uint64(b)
		if flags(head) == 0 {
			tail := binary.LittleEndian.Uint64(b[8:])
			// Align the last eight digits and pad the prefix with
			// leading zeroes. Shifting by 64 discards a whole word.
			shift := bits.TrailingZeros64(flags(tail)) &^ 7
			head -= zeros
			prefix := head << (64 - shift)
			last := head>>shift | (tail-zeros)<<(64-shift)
			r.rest = b[8+shift/8:]
			return int64(eight(prefix)*100000000 + eight(last))
		}
	}
	v, i := int64(first), 1
	for end := min(len(b), 16); i < end; i++ {
		d := b[i] - '0'
		if d > 9 {
			break
		}
		v = v*10 + int64(d)
	}
	r.rest = b[i:]
	return v
}

// Read parses one complete workflow. Counting delimiters determines exact
// output sizes for valid inputs but never substitutes for checking syntax.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	if len(data) < 12 || len(data) > maxSize {
		return nil, nil, nil, false
	}
	r := cursor{data}
	if !r.take('[') || !r.take('[') {
		return nil, nil, nil, false
	}
	end := bytes.IndexByte(r.rest, ']')
	if end <= 0 {
		return nil, nil, nil, false
	}
	n := 1 + bytes.Count(r.rest[:end], []byte{','})
	if n > maxCount || end < 2*n-1 || len(r.rest)-end < 2*n+7 {
		return nil, nil, nil, false
	}
	next := make([]int, n)
	for i := range next {
		if i != 0 && !r.take(',') {
			return nil, nil, nil, false
		}
		x := r.small()
		if uint(x) >= uint(n) {
			return nil, nil, nil, false
		}
		next[i] = x
	}
	if !r.take(']') || !r.take(',') || !r.take('[') {
		return nil, nil, nil, false
	}
	cost := make([]int64, n)
	for i := range cost {
		if i != 0 && !r.take(',') {
			return nil, nil, nil, false
		}
		v := r.small()
		if v < -1000000 || v > 1000000 {
			return nil, nil, nil, false
		}
		cost[i] = int64(v)
	}
	if !r.take(']') || !r.take(',') || !r.take('[') {
		return nil, nil, nil, false
	}
	m := bytes.Count(r.rest, []byte{'['})
	if m > maxCount || len(r.rest) < 6*m+1 {
		return nil, nil, nil, false
	}
	queries := make([][2]int64, m)
	for i := range queries {
		if (i != 0 && !r.take(',')) || !r.take('[') {
			return nil, nil, nil, false
		}
		x := r.small()
		if uint(x) >= uint(n) || !r.take(',') {
			return nil, nil, nil, false
		}
		t := r.ticks()
		if t < 0 || t > maxTicks || !r.take(']') {
			return nil, nil, nil, false
		}
		queries[i] = [2]int64{int64(x), t}
	}
	if !r.take(']') || !r.take(']') || len(trim(r.rest)) != 0 {
		return nil, nil, nil, false
	}
	return next, cost, queries, true
}
