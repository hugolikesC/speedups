package main

import "math/bits"

const pairsBW = "00010203040506070809" +
	"10111213141516171819" +
	"20212223242526272829" +
	"30313233343536373839" +
	"40414243444546474849" +
	"50515253545556575859" +
	"60616263646566676869" +
	"70717273747576777879" +
	"80818283848586878889" +
	"90919293949596979899"

// Each number needs a leading '[' or ',' plus its digits. Charge the
// largest width in each word, then remove one byte for each shorter
// number in the three words straddling a decimal boundary.
func sizeBW(row []uint64) int {
	n := 1 // closing bracket
	for i, w := range row {
		if w == 0 {
			continue
		}
		count := bits.OnesCount64(w)
		switch {
		case i == 0:
			n += 3*count - bits.OnesCount64(w&((1<<9)-1))
		case i == 99/64:
			n += 4*count - bits.OnesCount64(w&((1<<(99%64))-1))
		case i < 999/64:
			n += 4 * count
		case i == 999/64:
			n += 5*count - bits.OnesCount64(w&((1<<(999%64))-1))
		default:
			n += 5 * count
		}
	}
	return max(2, n)
}

func appendBW(dst []byte, row []uint64) []byte {
	// Discard an empty suffix before both passes. Bit positions stay fixed.
	for len(row) > 0 && row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}
	if len(row) == 0 {
		return append(dst, '[', ']')
	}
	// Skip sizing when even a fully populated row fits.
	if room := cap(dst) - len(dst); room < 1+5*64*len(row) {
		if n := sizeBW(row); n > room {
			// Allow geometric growth when appending many rows to one buffer.
			buf := make([]byte, len(dst), max(len(dst)+n, cap(dst)+cap(dst)/4))
			copy(buf, dst)
			dst = buf
		}
	}

	sep := byte('[')
	for i, w := range row {
		for ; w != 0; w &= w - 1 {
			id := uint32(64*i + bits.TrailingZeros64(w) + 1)
			hi, lo := 2*(id/100), 2*(id%100)
			switch {
			case id >= 1000:
				dst = append(dst, sep, pairsBW[hi], pairsBW[hi+1], pairsBW[lo], pairsBW[lo+1])
			case id >= 100:
				dst = append(dst, sep, pairsBW[hi+1], pairsBW[lo], pairsBW[lo+1])
			case id >= 10:
				dst = append(dst, sep, pairsBW[lo], pairsBW[lo+1])
			default:
				dst = append(dst, sep, byte('0'+id))
			}
			sep = ','
		}
	}
	return append(dst, ']')
}
