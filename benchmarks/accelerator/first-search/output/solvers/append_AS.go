package main

import "math/bits"

// Each two-digit suffix occupies three bytes including its separator.
const suffixAS = "00,01,02,03,04,05,06,07,08,09," +
	"10,11,12,13,14,15,16,17,18,19," +
	"20,21,22,23,24,25,26,27,28,29," +
	"30,31,32,33,34,35,36,37,38,39," +
	"40,41,42,43,44,45,46,47,48,49," +
	"50,51,52,53,54,55,56,57,58,59," +
	"60,61,62,63,64,65,66,67,68,69," +
	"70,71,72,73,74,75,76,77,78,79," +
	"80,81,82,83,84,85,86,87,88,89," +
	"90,91,92,93,94,95,96,97,98,99,"

// The row has a match. Count the opening bracket and one separator per
// term. Only the words containing 10, 100 or 1000 straddle digit widths.
func reserveAS(dst []byte, row []uint64) []byte {
	need := 1
	for i, w := range row {
		if w == 0 {
			continue
		}
		hits := bits.OnesCount64(w)
		switch {
		case i == 0:
			need += 3*hits - bits.OnesCount64(w&(1<<9-1))
		case i == 1:
			need += 4*hits - bits.OnesCount64(w&(1<<(99-64)-1))
		case i < 15:
			need += 4 * hits
		case i == 15:
			need += 5*hits - bits.OnesCount64(w&(1<<(999-15*64)-1))
		default:
			need += 5 * hits
		}
	}
	if need <= cap(dst)-len(dst) {
		return dst
	}
	// Leave growth room for callers appending successive rows.
	buf := make([]byte, len(dst), max(len(dst)+need, cap(dst)+cap(dst)/2))
	copy(buf, dst)
	return buf
}

// Emit [first, stop) in groups with a common hundreds prefix. Two-digit
// terms can be copied together. For wider terms share one append per four.
func runAS(dst []byte, first, stop int) []byte {
	for first < 10 && first < stop {
		dst = append(dst, '0'+byte(first), ',')
		first++
	}
	for first < stop {
		high := first / 100
		end := min(stop, 100*(high+1))
		low := suffixAS[3*(first-high*100) : 3*(end-high*100)]
		switch {
		case high == 0:
			dst = append(dst, low...)
		case high < 10:
			a := '0' + byte(high)
			for len(low) >= 12 {
				dst = append(dst, a, low[0], low[1], ',', a, low[3], low[4], ',',
					a, low[6], low[7], ',', a, low[9], low[10], ',')
				low = low[12:]
			}
			for len(low) >= 3 {
				dst = append(dst, a, low[0], low[1], ',')
				low = low[3:]
			}
		default:
			a, b := suffixAS[3*high], suffixAS[3*high+1]
			for len(low) >= 12 {
				dst = append(dst, a, b, low[0], low[1], ',', a, b, low[3], low[4], ',',
					a, b, low[6], low[7], ',', a, b, low[9], low[10], ',')
				low = low[12:]
			}
			for len(low) >= 3 {
				dst = append(dst, a, b, low[0], low[1], ',')
				low = low[3:]
			}
		}
		first = end
	}
	return dst
}

func appendAS(dst []byte, row []uint64) []byte {
	for len(row) > 0 && row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}
	if len(row) == 0 {
		return append(dst, '[', ']')
	}
	if cap(dst)-len(dst) < 1+5*64*len(row) {
		dst = reserveAS(dst, row)
	}
	dst = append(dst, '[')
	for i := 0; i < len(row); i++ {
		w := row[i]
		// Keep full words in one run, even across a decimal boundary.
		if w == ^uint64(0) {
			first := 64*i + 1
			for i+1 < len(row) && row[i+1] == w {
				i++
			}
			dst = runAS(dst, first, 64*(i+1)+1)
			continue
		}
		for w != 0 {
			bit := bits.TrailingZeros64(w)
			n := i*64 + bit + 1
			// Once aligned, eight low ones justify finding the entire run.
			if tail := w >> bit; byte(tail) == 255 {
				width := bits.TrailingZeros64(^tail)
				dst = runAS(dst, n, n+width)
				w &= ^uint64(0) << (bit + width)
				continue
			}
			w &= w - 1
			if n < 10 {
				dst = append(dst, '0'+byte(n), ',')
				continue
			}
			hi, lo := n/100, 3*(n%100)
			if hi == 0 {
				dst = append(dst, suffixAS[lo], suffixAS[lo+1], ',')
			} else if hi < 10 {
				dst = append(dst, '0'+byte(hi), suffixAS[lo], suffixAS[lo+1], ',')
			} else {
				dst = append(dst, suffixAS[3*hi], suffixAS[3*hi+1], suffixAS[lo], suffixAS[lo+1], ',')
			}
		}
	}
	dst[len(dst)-1] = ']'
	return dst
}
