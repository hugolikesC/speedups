package main

import "math/bits"

// Count a separator with every number, then one closing bracket. Only
// three bitmap words straddle a change in the number of decimal digits.
func reserveCJ(dst []byte, row []uint64, first int) []byte {
	need := 1
	for i, mask := range row {
		if mask == 0 {
			continue
		}
		n := bits.OnesCount64(mask)
		k := first + i
		switch {
		case k == 0: // 1..64
			need += 3*n - bits.OnesCount64(mask&((1<<9)-1))
		case k == 1: // 65..128
			need += 4*n - bits.OnesCount64(mask&((1<<35)-1))
		case k < 15:
			need += 4 * n
		case k == 15: // 961..1024
			need += 5*n - bits.OnesCount64(mask&((1<<39)-1))
		default:
			need += 5 * n
		}
	}
	if need > cap(dst)-len(dst) {
		// Size an empty destination exactly. Leave room for further rows
		// when a long prefix would otherwise need copying on every call.
		room := max(need, len(dst)/4)
		dst = append(make([]byte, 0, len(dst)+room), dst...)
	}
	return dst
}

// For dense words above 128, share the leading digits of numbers from
// the same group of ten. The last digit is just the bit position measured
// from the start of the group, which can be before this bitmap word.
func denseCJ(dst []byte, mask uint64, base int) []byte {
	for mask != 0 {
		prefix := uint32(base+bits.TrailingZeros64(mask)) / 10
		start := int(10*prefix) - base
		// A shift of 64 or more leaves the whole remainder in this group.
		group := mask & ((uint64(1) << uint(start+10)) - 1)
		mask ^= group
		tens := byte('0' + prefix%10)
		if prefix < 100 {
			hundreds := byte('0' + prefix/10)
			for group != 0 {
				last := byte('0' + bits.TrailingZeros64(group) - start)
				dst = append(dst, ',', hundreds, tens, last)
				group &= group - 1
			}
		} else {
			thousands := byte('0' + prefix/100)
			hundreds := byte('0' + prefix/10%10)
			for group != 0 {
				last := byte('0' + bits.TrailingZeros64(group) - start)
				dst = append(dst, ',', thousands, hundreds, tens, last)
				group &= group - 1
			}
		}
	}
	return dst
}

func appendCJ(dst []byte, row []uint64) []byte {
	first := 0
	for first < len(row) && row[first] == 0 {
		first++
	}
	if first == len(row) {
		return append(dst, '[', ']')
	}
	row = row[first:]
	for row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}
	if cap(dst)-len(dst) < 5*64*len(row)+1 {
		dst = reserveCJ(dst, row, first)
	}

	from := len(dst)
	for i, mask := range row {
		if mask == 0 {
			continue
		}
		base := 64*(first+i) + 1
		// Use groups only with several numbers per decade on average.
		if base > 128 && bits.OnesCount64(mask) >= 16 {
			dst = denseCJ(dst, mask, base)
			continue
		}
		for mask != 0 {
			n := uint32(base + bits.TrailingZeros64(mask))
			mask &= mask - 1
			last := byte('0' + n%10)
			switch {
			case n < 10:
				dst = append(dst, ',', last)
			case n < 100:
				dst = append(dst, ',', byte('0'+n/10), last)
			case n < 1000:
				dst = append(dst, ',', byte('0'+n/100), byte('0'+n/10%10), last)
			default:
				dst = append(dst, ',', byte('0'+n/1000), byte('0'+n/100%10), byte('0'+n/10%10), last)
			}
		}
	}
	// Reuse the first comma so no number needs a special separator test.
	dst[from] = '['
	return append(dst, ']')
}
