package main

import "math/bits"

const singlesBO = (1 << 9) - 1

// A two-digit suffix and its separator. Below 100 a consecutive run
// of two-digit IDs is already contiguous in this string.
const suffixBO = "00,01,02,03,04,05,06,07,08,09," +
	"10,11,12,13,14,15,16,17,18,19," +
	"20,21,22,23,24,25,26,27,28,29," +
	"30,31,32,33,34,35,36,37,38,39," +
	"40,41,42,43,44,45,46,47,48,49," +
	"50,51,52,53,54,55,56,57,58,59," +
	"60,61,62,63,64,65,66,67,68,69," +
	"70,71,72,73,74,75,76,77,78,79," +
	"80,81,82,83,84,85,86,87,88,89," +
	"90,91,92,93,94,95,96,97,98,99,"

// Count only if the existing space might be insufficient. Each ID
// includes a comma, and the last comma becomes the closing bracket.
func reserveBO(dst []byte, row []uint64) []byte {
	room := cap(dst) - len(dst)
	limit := 64 * len(row)
	// Start at four digits each and subtract each missing decimal place.
	if room >= 1+5*limit-9-min(limit, 99)-min(limit, 999) {
		return dst
	}
	// The first 9 IDs, 65..99 and 961..999 are one digit shorter
	// than the rest of their respective words.
	n := 1 + 3*bits.OnesCount64(row[0]) - bits.OnesCount64(row[0]&singlesBO)
	if len(row) > 1 {
		n -= bits.OnesCount64(row[1] & ((1 << 35) - 1))
	}
	if len(row) > 15 {
		n -= bits.OnesCount64(row[15] & ((1 << 39) - 1))
	}
	split := min(15, len(row))
	for _, m := range row[1:split] {
		n += 4 * bits.OnesCount64(m)
	}
	for _, m := range row[split:] {
		n += 5 * bits.OnesCount64(m)
	}
	if n > room {
		dst = append(dst, make([]byte, n)...)[:len(dst)]
	}
	return dst
}

func appendBO(dst []byte, row []uint64) []byte {
	for len(row) > 0 && row[len(row)-1] == 0 {
		row = row[:len(row)-1]
	}
	if len(row) == 0 {
		return append(dst, '[', ']')
	}
	dst = append(reserveBO(dst, row), '[')
	for m := row[0] & singlesBO; m != 0; m &= m - 1 {
		dst = append(dst, '1'+byte(bits.TrailingZeros64(m)), ',')
	}
	if m := row[0] &^ singlesBO; m != 0 {
		dst = groupBO(dst, m, 0, 1)
	}
	for i, m := range row[1:] {
		if m == 0 {
			continue
		}
		// A word spans at most two hundreds. Split before computing
		// the common leading digits, so holes never change the prefix.
		base := 64*i + 65
		high, low := base/100, base%100
		if low+64 > 100 {
			width := uint(100 - low)
			if left := m & ((1 << width) - 1); left != 0 {
				dst = groupBO(dst, left, high, low)
			}
			m >>= width
			high, low = high+1, 0
		}
		if m != 0 {
			dst = groupBO(dst, m, high, low)
		}
	}
	dst[len(dst)-1] = ']'
	return dst
}

// The leading digits stay fixed. A bit selects suffix low + its index.
// Four consecutive low bits let us append four IDs at a time.
func groupBO(dst []byte, m uint64, high, low int) []byte {
	s := suffixBO[3*low:]
	if high == 0 && m&(m>>1) == 0 {
		// Isolated hits have no longer runs to copy.
		for m != 0 {
			k := 3 * bits.TrailingZeros64(m)
			dst = append(dst, s[k], s[k+1], ',')
			m &= m - 1
		}
	} else if high == 0 {
		for m != 0 {
			// Adding the lowest bit carries through precisely its run.
			next := m + (m & -m)
			start, end := bits.TrailingZeros64(m), bits.TrailingZeros64(next)
			dst = append(dst, s[3*start:3*end]...)
			m &= next
		}
	} else if high < 10 {
		a := '0' + byte(high)
		for m&15 == 15 {
			q := s[:12]
			dst = append(dst, a, q[0], q[1], ',', a, q[3], q[4], ',',
				a, q[6], q[7], ',', a, q[9], q[10], ',')
			m >>= 4
			s = s[12:]
		}
		for m != 0 {
			k := 3 * bits.TrailingZeros64(m)
			dst = append(dst, a, s[k], s[k+1], ',')
			m &= m - 1
		}
	} else {
		a, b := suffixBO[3*high], suffixBO[3*high+1]
		for m&15 == 15 {
			q := s[:12]
			dst = append(dst, a, b, q[0], q[1], ',', a, b, q[3], q[4], ',',
				a, b, q[6], q[7], ',', a, b, q[9], q[10], ',')
			m >>= 4
			s = s[12:]
		}
		for m != 0 {
			k := 3 * bits.TrailingZeros64(m)
			dst = append(dst, a, b, s[k], s[k+1], ',')
			m &= m - 1
		}
	}
	return dst
}
