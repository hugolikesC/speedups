package parser

import (
	"bytes"
	"encoding/binary"
)

const (
	maxBytes = 16 << 20
	maxCount = 200000
	maxTicks = 1000000000000000
)

type reader struct {
	data []byte
}

func skip(data []byte) []byte {
	for len(data) > 0 {
		switch data[0] {
		case ' ', '\n', '\r', '\t':
			data = data[1:]
		default:
			return data
		}
	}
	return data
}

func (r *reader) take(want byte) bool {
	b := r.data
	if len(b) > 0 && b[0] != want && b[0] <= ' ' {
		b = skip(b)
	}
	if len(b) == 0 || b[0] != want {
		return false
	}
	r.data = b[1:]
	return true
}

// The first test restricts every lane to 0x30..0x3f, so adding six
// cannot carry between bytes. The second excludes 0x3a..0x3f.
// Pairing digits successively gives values below 100, 10000 and 10^8.
func four(b []byte) int {
	const mask = 0xf0f0f0f0
	const ascii = 0x30303030
	w := binary.LittleEndian.Uint32(b)
	if w&mask != ascii || (w+0x06060606)&mask != ascii {
		return -1
	}
	w -= ascii
	w = (w*10 + w>>8) & 0x00ff00ff
	return int((w*100 + w>>16) & 0xffff)
}

func eight(b []byte) int64 {
	const mask = 0xf0f0f0f0f0f0f0f0
	const ascii = 0x3030303030303030
	w := binary.LittleEndian.Uint64(b)
	if w&mask != ascii || (w+0x0606060606060606)&mask != ascii {
		return -1
	}
	w -= ascii
	w = (w*10 + w>>8) & 0x00ff00ff00ff00ff
	w = (w*100 + w>>16) & 0x0000ffff0000ffff
	return int64((w*10000 + w>>32) & 0xffffffff)
}

// Every index or cost must have at least five more bytes after its last
// digit. The shortest suffixes are ",0]]]" and "],[]]". A zero consumes
// one digit only. Every caller then requires punctuation, rejecting padding.
func (r *reader) small() (int, bool) {
	b := r.data
	if len(b) > 0 && b[0] <= ' ' {
		b = skip(b)
	}
	neg := len(b) > 0 && b[0] == '-'
	if neg {
		b = b[1:]
	}
	if len(b) < 6 || b[0] < '0' || b[0] > '9' {
		return 0, false
	}
	v := int(b[0] - '0')
	k := 1
	if v != 0 && b[1]-'0' <= 9 {
		if group := four(b); group >= 0 {
			v, k = group, 4
			for k < min(7, len(b)) && b[k]-'0' <= 9 {
				v = v*10 + int(b[k]-'0')
				k++
			}
		} else {
			v, k = v*10+int(b[1]-'0'), 2
			if b[2]-'0' <= 9 {
				v, k = v*10+int(b[2]-'0'), 3
			}
		}
	}
	r.data = b[k:]
	if neg {
		v = -v
	}
	return v, true
}

func (r *reader) ticks() (int64, bool) {
	b := r.data
	if len(b) > 0 && b[0] <= ' ' {
		b = skip(b)
	}
	if len(b) == 0 {
		return 0, false
	}
	if b[0] == '-' {
		if len(b) < 2 || b[1] != '0' {
			return 0, false
		}
		r.data = b[2:]
		return 0, true
	}
	if b[0] == '0' {
		r.data = b[1:]
		return 0, true
	}
	if b[0] < '1' || b[0] > '9' {
		return 0, false
	}
	if len(b) > 1 && b[1]-'0' > 9 {
		r.data = b[1:]
		return int64(b[0] - '0'), true
	}
	// Even sixteen nines fit int64. The required closing bracket
	// rejects any seventeenth digit, without scanning a huge numeral.
	end := min(16, len(b))
	var v int64
	k := 0
	if end >= 8 {
		if group := eight(b); group >= 0 {
			v, k = group, 8
		}
	}
	if end-k >= 4 {
		if group := four(b[k:]); group >= 0 {
			v, k = v*10000+int64(group), k+4
		}
	}
	for k < end && b[k]-'0' <= 9 {
		v = v*10 + int64(b[k]-'0')
		k++
	}
	r.data = b[k:]
	return v, v <= maxTicks
}

// Read accepts only the three arrays defining a deterministic workflow.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	if len(data) < 12 || len(data) > maxBytes {
		return nil, nil, nil, false
	}
	r := reader{data}
	if !r.take('[') || !r.take('[') {
		return nil, nil, nil, false
	}
	end := bytes.IndexByte(r.data, ']')
	if end < 1 {
		return nil, nil, nil, false
	}
	n := 1 + bytes.Count(r.data[:end], []byte{','})
	if n > maxCount || end < 2*n-1 || len(r.data)-end-1 < 2*n+6 {
		return nil, nil, nil, false
	}
	next := make([]int, n)
	for i := range next {
		if i > 0 && !r.take(',') {
			return nil, nil, nil, false
		}
		v, ok := r.small()
		if !ok || v < 0 || v >= n {
			return nil, nil, nil, false
		}
		next[i] = v
	}
	if !r.take(']') || !r.take(',') || !r.take('[') {
		return nil, nil, nil, false
	}
	cost := make([]int64, n)
	for i := range cost {
		if i > 0 && !r.take(',') {
			return nil, nil, nil, false
		}
		v, ok := r.small()
		if !ok || v < -1000000 || v > 1000000 {
			return nil, nil, nil, false
		}
		cost[i] = int64(v)
	}
	if !r.take(']') || !r.take(',') || !r.take('[') {
		return nil, nil, nil, false
	}
	m := 0
	if len(r.data) > 0 && r.data[0] != ']' {
		m = bytes.Count(r.data, []byte{'['})
		if m > maxCount || len(r.data) < 6*m+1 {
			return nil, nil, nil, false
		}
	}
	queries := make([][2]int64, m)
	for i := range queries {
		if (i > 0 && !r.take(',')) || !r.take('[') {
			return nil, nil, nil, false
		}
		start, ok := r.small()
		if !ok || start < 0 || start >= n || !r.take(',') {
			return nil, nil, nil, false
		}
		t, ok := r.ticks()
		if !ok || !r.take(']') {
			return nil, nil, nil, false
		}
		queries[i] = [2]int64{int64(start), t}
	}
	if !r.take(']') || !r.take(']') || len(skip(r.data)) != 0 {
		return nil, nil, nil, false
	}
	return next, cost, queries, true
}
