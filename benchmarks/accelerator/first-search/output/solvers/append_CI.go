package main

import "math/bits"

// Every two-digit suffix, indexed by twice its value.
const pairsCI = "0001020304050607080910111213141516171819" +
	"2021222324252627282930313233343536373839" +
	"4041424344454647484950515253545556575859" +
	"6061626364656667686970717273747576777879" +
	"8081828384858687888990919293949596979899"

const singleDigitsCI = 1<<9 - 1

// On a tight buffer, reserve once. Count each number with a trailing
// comma. Only words containing 9, 99 and 999 straddle digit widths.
func reserveCI(dst []byte, row []uint64) []byte {
	n := 1
	for _, w := range row[:min(16, len(row))] {
		n += 4 * bits.OnesCount64(w)
	}
	// Correct for shorter IDs in the first two words and IDs above 999.
	n -= bits.OnesCount64(row[0]) + bits.OnesCount64(row[0]&singleDigitsCI)
	if len(row) > 1 {
		n -= bits.OnesCount64(row[1] & (1<<(99-64) - 1))
	}
	if len(row) >= 16 {
		n += bits.OnesCount64(row[15] >> (999 - 15*64))
		for _, w := range row[16:] {
			n += 5 * bits.OnesCount64(w)
		}
	}
	if n > cap(dst)-len(dst) {
		start := len(dst)
		dst = append(dst, make([]byte, n)...)
		dst = dst[:start]
	}
	return dst
}

// A sparse word can go straight to the suffix lookup without splitting.
func singletonCI(dst []byte, number uint32) []byte {
	if number < 10 {
		return append(dst, '0'+byte(number), ',')
	}
	hi, lo := 2*(number/100), 2*(number%100)
	if hi == 0 {
		return append(dst, pairsCI[lo], pairsCI[lo+1], ',')
	}
	if hi < 20 {
		return append(dst, pairsCI[hi+1], pairsCI[lo], pairsCI[lo+1], ',')
	}
	return append(dst, pairsCI[hi], pairsCI[hi+1], pairsCI[lo], pairsCI[lo+1], ',')
}

func appendCI(dst []byte, row []uint64) []byte {
	for len(row) > 0 && row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}
	if len(row) == 0 {
		return append(dst, '[', ']')
	}
	// If even the all-set row fits, skip the population counts.
	slots := 64 * len(row)
	maxSize := 1 + 4*slots - 9 - min(slots, 99) + max(slots-999, 0)
	if cap(dst)-len(dst) < maxSize {
		dst = reserveCI(dst, row)
	}
	dst = append(dst, '[')
	for i, word := range row {
		if word == 0 {
			continue
		}
		base := 64*i + 1
		if word&(word-1) == 0 {
			dst = singletonCI(dst, uint32(base+bits.TrailingZeros64(word)))
			continue
		}
		// A word spans at most two hundreds. Split at that boundary
		// once, so each inner loop has a fixed prefix and no division.
		for word != 0 {
			hundreds, offset := base/100, base%100
			span := 100 - offset
			section := word & (uint64(1)<<span - 1)
			word >>= span
			base += span
			switch {
			case hundreds == 0:
				if i == 0 {
					for one := section & singleDigitsCI; one != 0; one &= one - 1 {
						dst = append(dst, '1'+byte(bits.TrailingZeros64(one)), ',')
					}
					section &^= singleDigitsCI
				}
				for ; section != 0; section &= section - 1 {
					k := 2 * (offset + bits.TrailingZeros64(section))
					dst = append(dst, pairsCI[k], pairsCI[k+1], ',')
				}
			case hundreds < 10:
				// IDs 100 through 999 account for most of a medium row.
				prefix := '0' + byte(hundreds)
				for ; section != 0; section &= section - 1 {
					k := 2 * (offset + bits.TrailingZeros64(section))
					dst = append(dst, prefix, pairsCI[k], pairsCI[k+1], ',')
				}
			default:
				a, b := pairsCI[2*hundreds], pairsCI[2*hundreds+1]
				for ; section != 0; section &= section - 1 {
					k := 2 * (offset + bits.TrailingZeros64(section))
					dst = append(dst, a, b, pairsCI[k], pairsCI[k+1], ',')
				}
			}
		}
	}
	// At least one bit is set, so the last comma can close the array.
	dst[len(dst)-1] = ']'
	return dst
}
