package main

import "math/bits"

const pairsAM = "0001020304050607080910111213141516171819" +
	"2021222324252627282930313233343536373839" +
	"4041424344454647484950515253545556575859" +
	"6061626364656667686970717273747576777879" +
	"8081828384858687888990919293949596979899"

// sizeAM includes an opening bracket and one delimiter per set bit.
// Only words 0, 1 and 15 cross decimal widths. In these words, subtract
// one byte for each ID below 10, 100 and 1000 respectively.
func sizeAM(row []uint64, first int) int {
	size := 1
	for i := first; i < len(row); i++ {
		w := row[i]
		if w == 0 {
			continue
		}
		count := bits.OnesCount64(w)
		switch {
		case i == 0:
			size += 3*count - bits.OnesCount64(w&(1<<9-1))
		case i == 1:
			size += 4*count - bits.OnesCount64(w&(1<<35-1))
		case i < 15:
			size += 4 * count
		case i == 15:
			size += 5*count - bits.OnesCount64(w&(1<<39-1))
		default:
			size += 5 * count
		}
	}
	return size
}

// appendAM appends the matching one-based term IDs as a compact JSON array.
func appendAM(dst []byte, row []uint64) []byte {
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

	// An ample buffer needs no counting pass. Otherwise grow at most once.
	if spare := cap(dst) - len(dst); spare < 1+5*64*(len(row)-first) {
		if need := sizeAM(row, first); need > spare {
			// Size a fresh result exactly. Allow growth when accumulating rows
			// so we need not copy a long prefix on every call.
			out := make([]byte, len(dst), len(dst)+max(need, len(dst)/2))
			copy(out, dst)
			dst = out
		}
	}

	dst = append(dst, '[')
	for i := first; i < len(row); i++ {
		base := uint32(64*i + 1)
		for w := row[i]; w != 0; w &= w - 1 {
			n := base + uint32(bits.TrailingZeros64(w))
			if n < 100 {
				if n < 10 {
					dst = append(dst, '0'+byte(n), ',')
				} else {
					j := 2 * n
					dst = append(dst, pairsAM[j], pairsAM[j+1], ',')
				}
				continue
			}
			// Keep the low pair at full width even for remainders below ten.
			hi, lo := n/100, 2*(n%100)
			if hi < 10 {
				dst = append(dst, '0'+byte(hi), pairsAM[lo], pairsAM[lo+1], ',')
			} else {
				j := 2 * hi
				dst = append(dst, pairsAM[j], pairsAM[j+1], pairsAM[lo], pairsAM[lo+1], ',')
			}
		}
	}
	// The first word we kept contains at least one ID.
	dst[len(dst)-1] = ']'
	return dst
}
