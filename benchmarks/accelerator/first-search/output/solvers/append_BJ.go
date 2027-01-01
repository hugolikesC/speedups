package main

import "math/bits"

// Each two-digit suffix starts at twice its value.
const pairsBJ = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// Each number has a one-byte prefix. Only the closing bracket is extra.
// Three words straddle a decimal boundary. Their low bits need one fewer
// digit than the others, up to and including terms 9, 99 and 999.
func sizeBJ(row []uint64, first int) int {
	n := 1
	for i := first; i < len(row); i++ {
		w := row[i]
		if w == 0 {
			continue
		}
		count := bits.OnesCount64(w)
		switch {
		case i == 0:
			n += 3*count - bits.OnesCount64(w&((1<<9)-1))
		case i == 1:
			n += 4*count - bits.OnesCount64(w&((1<<35)-1))
		case i < 15:
			n += 4 * count
		case i == 15:
			n += 5*count - bits.OnesCount64(w&((1<<39)-1))
		default:
			n += 5 * count
		}
	}
	return n
}

func appendBJ(dst []byte, row []uint64) []byte {
	first := 0
	for first < len(row) && row[first] == 0 {
		first++
	}
	if first == len(row) {
		return append(dst, '[', ']')
	}
	for row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}

	// Skip counting when the caller's buffer can fit even a full row.
	// Otherwise grow at most once and preserve append's capacity growth.
	spare := cap(dst) - len(dst)
	if spare < 1+5*64*(len(row)-first) {
		if need := sizeBJ(row, first); need > spare {
			dst = append(dst, make([]byte, need)...)[:len(dst)]
		}
	}

	// The lowest set bit gets the opening bracket. All subsequent bits
	// get a leading comma, even after a run of empty words.
	prefix := byte('[')
	for i := first; i < len(row); i++ {
		base := i*64 + 1
		for w := row[i]; w != 0; w &= w - 1 {
			id := uint(base + bits.TrailingZeros64(w))
			switch {
			case id >= 1000:
				hi, lo := 2*(id/100), 2*(id%100)
				dst = append(dst, prefix, pairsBJ[hi], pairsBJ[hi+1], pairsBJ[lo], pairsBJ[lo+1])
			case id >= 100:
				lo := 2 * (id % 100)
				dst = append(dst, prefix, '0'+byte(id/100), pairsBJ[lo], pairsBJ[lo+1])
			case id >= 10:
				dst = append(dst, prefix, pairsBJ[2*id], pairsBJ[2*id+1])
			default:
				dst = append(dst, prefix, '0'+byte(id))
			}
			prefix = ','
		}
	}
	return append(dst, ']')
}
