package main

import "math/bits"

const pairsCR = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// Count each term's digits and one comma. The last comma becomes the
// closing bracket. Only words 0, 1 and 15 can contain two digit widths.
func sizeCR(row []uint64, first int) int {
	n := 1
	for i := first; i < len(row); i++ {
		v := row[i]
		if v == 0 {
			continue
		}
		count := bits.OnesCount64(v)
		switch {
		case i == 0:
			n += 3*count - bits.OnesCount64(v&(1<<9-1))
		case i == 1:
			n += 4*count - bits.OnesCount64(v&(1<<(99-64)-1))
		case i < 15:
			n += 4 * count
		case i == 15:
			n += 5*count - bits.OnesCount64(v&(1<<(999-15*64)-1))
		default:
			n += 5 * count
		}
	}
	return n
}

// All numbers here share the same hundreds prefix. The remaining two
// digits start at low and advance by one per bit position.
func hundredCR(dst []byte, mask uint64, high, low int) []byte {
	switch {
	case high >= 10:
		a, b := pairsCR[2*high], pairsCR[2*high+1]
		for ; mask != 0; mask &= mask - 1 {
			k := 2 * (low + bits.TrailingZeros64(mask))
			dst = append(dst, a, b, pairsCR[k], pairsCR[k+1], ',')
		}
	case high != 0:
		a := byte('0' + high)
		for ; mask != 0; mask &= mask - 1 {
			k := 2 * (low + bits.TrailingZeros64(mask))
			dst = append(dst, a, pairsCR[k], pairsCR[k+1], ',')
		}
	default:
		for ; mask != 0; mask &= mask - 1 {
			n := low + bits.TrailingZeros64(mask)
			if n < 10 {
				dst = append(dst, '0'+byte(n), ',')
			} else {
				dst = append(dst, pairsCR[2*n], pairsCR[2*n+1], ',')
			}
		}
	}
	return dst
}

func appendCR(dst []byte, row []uint64) []byte {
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

	// Skip counting if the available space fits a fully set row.
	// Otherwise grow at most once, preserving spare room for later rows.
	room := cap(dst) - len(dst)
	if room < 1+5*64*(len(row)-first) {
		if need := sizeCR(row, first); need > room {
			buf := make([]byte, len(dst), max(len(dst)+need, cap(dst)+cap(dst)/2))
			copy(buf, dst)
			dst = buf
		}
	}
	dst = append(dst, '[')
	for i := first; i < len(row); i++ {
		v := row[i]
		if v == 0 {
			continue
		}
		base := 64*i + 1
		// Isolated hits need no split or intermediate digit buffer.
		if v&(v-1) == 0 {
			n := base + bits.TrailingZeros64(v)
			h := n / 100
			k := 2 * (n - 100*h)
			switch {
			case n < 10:
				dst = append(dst, '0'+byte(n), ',')
			case n < 100:
				dst = append(dst, pairsCR[k], pairsCR[k+1], ',')
			case n < 1000:
				dst = append(dst, '0'+byte(h), pairsCR[k], pairsCR[k+1], ',')
			default:
				dst = append(dst, pairsCR[2*h], pairsCR[2*h+1], pairsCR[k], pairsCR[k+1], ',')
			}
			continue
		}
		// A word can span at most two hundreds. A shift of 64 or
		// more leaves the upper group empty.
		high := base / 100
		low := base - 100*high
		cut := 100 - low
		upper := v >> cut
		if lower := v ^ (upper << cut); lower != 0 {
			dst = hundredCR(dst, lower, high, low)
		}
		if upper != 0 {
			dst = hundredCR(dst, upper, high+1, 0)
		}
	}
	dst[len(dst)-1] = ']'
	return dst
}
