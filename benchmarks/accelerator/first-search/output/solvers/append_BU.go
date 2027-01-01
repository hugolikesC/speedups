package main

import "math/bits"

const pairsBU = "0001020304050607080910111213141516171819" +
	"2021222324252627282930313233343536373839" +
	"4041424344454647484950515253545556575859" +
	"6061626364656667686970717273747576777879" +
	"8081828384858687888990919293949596979899"

// Count a comma per match and reuse the last comma as the closing bracket.
// Only the words containing 10, 100 or 1000 straddle a digit boundary.
// A count of one signals an empty row.
func sizeBU(row []uint64) int {
	size := 1
	for i, w := range row {
		if w == 0 {
			continue
		}
		count := bits.OnesCount64(w)
		switch {
		case i == 0:
			size += 3*count - bits.OnesCount64(w&((1<<9)-1))
		case i == 1:
			size += 4*count - bits.OnesCount64(w&((1<<35)-1))
		case i < 15:
			size += 4 * count
		case i == 15:
			size += 5*count - bits.OnesCount64(w&((1<<39)-1))
		default:
			size += 5 * count
		}
	}
	return size
}

// All numbers here have at least two digits and share the same prefix.
// Removing the lowest set bit four times gives four ordered suffixes,
// even when the matching term numbers are far apart.
func groupBU(dst []byte, w uint64, prefix, low int) []byte {
	h, l := pairsBU[2*prefix], pairsBU[2*prefix+1]
	consecutive := w&(w+1) == 0
	for n := bits.OnesCount64(w); n >= 4; n -= 4 {
		var a, b, c, d int
		if consecutive {
			a = 2 * low
			b, c, d = a+2, a+4, a+6
			low += 4
			w >>= 4
		} else {
			a = 2 * (low + bits.TrailingZeros64(w))
			w &= w - 1
			b = 2 * (low + bits.TrailingZeros64(w))
			w &= w - 1
			c = 2 * (low + bits.TrailingZeros64(w))
			w &= w - 1
			d = 2 * (low + bits.TrailingZeros64(w))
			w &= w - 1
		}
		switch {
		case prefix >= 10:
			dst = append(dst, h, l, pairsBU[a], pairsBU[a+1], ',',
				h, l, pairsBU[b], pairsBU[b+1], ',',
				h, l, pairsBU[c], pairsBU[c+1], ',',
				h, l, pairsBU[d], pairsBU[d+1], ',')
		case prefix != 0:
			dst = append(dst, l, pairsBU[a], pairsBU[a+1], ',',
				l, pairsBU[b], pairsBU[b+1], ',',
				l, pairsBU[c], pairsBU[c+1], ',',
				l, pairsBU[d], pairsBU[d+1], ',')
		default:
			dst = append(dst, pairsBU[a], pairsBU[a+1], ',',
				pairsBU[b], pairsBU[b+1], ',',
				pairsBU[c], pairsBU[c+1], ',',
				pairsBU[d], pairsBU[d+1], ',')
		}
	}
	for w != 0 {
		i := 2 * (low + bits.TrailingZeros64(w))
		w &= w - 1
		switch {
		case prefix >= 10:
			dst = append(dst, h, l, pairsBU[i], pairsBU[i+1], ',')
		case prefix != 0:
			dst = append(dst, l, pairsBU[i], pairsBU[i+1], ',')
		default:
			dst = append(dst, pairsBU[i], pairsBU[i+1], ',')
		}
	}
	return dst
}

func appendBU(dst []byte, row []uint64) []byte {
	start := len(dst)
	if cap(dst)-start < 1+320*len(row) {
		n := sizeBU(row)
		if n == 1 {
			return append(dst, '[', ']')
		}
		if n > cap(dst)-start {
			// Reserve once, allowing geometric growth across repeated appends.
			buf := make([]byte, start, max(start+n, cap(dst)+cap(dst)/2))
			copy(buf, dst)
			dst = buf
		}
	}
	dst = append(dst, '[')
	for i, w := range row {
		if w == 0 {
			continue
		}
		if i == 0 {
			for w&511 != 0 {
				dst = append(dst, '1'+byte(bits.TrailingZeros64(w)), ',')
				w &= w - 1
			}
			if w != 0 {
				dst = groupBU(dst, w>>9, 0, 10)
			}
			continue
		}
		// A 64-bit word can cross at most one multiple of 100.
		base := 64*i + 1
		prefix, low := base/100, base%100
		split := 100 - low
		if tail := w >> split; tail != 0 {
			if head := w & ((uint64(1) << split) - 1); head != 0 {
				dst = groupBU(dst, head, prefix, low)
			}
			dst = groupBU(dst, tail, prefix+1, 0)
		} else {
			dst = groupBU(dst, w, prefix, low)
		}
	}
	if len(dst) == start+1 {
		return append(dst, ']')
	}
	dst[len(dst)-1] = ']'
	return dst
}
