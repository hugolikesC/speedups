package engine

const (
	checkedMin int64 = -1 << 63
	checkedMax int64 = 1<<63 - 1
)

type checkedVec [16]int64
type checkedAffine [16][17]int64

func checkedSum(a, b int64) (int64, bool) {
	if (b > 0 && a > checkedMax-b) || (b < 0 && a < checkedMin-b) {
		return 0, false
	}
	return a + b, true
}

func checkedDiff(a, b int64) (int64, bool) {
	if (b > 0 && a < checkedMin+b) || (b < 0 && a > checkedMax+b) {
		return 0, false
	}
	return a - b, true
}

func checkedProduct(a, b int64) (int64, bool) {
	if a >= -1<<31 && a <= 1<<31 && b >= -1<<31 && b <= 1<<31 {
		return a * b, true
	}
	switch {
	case a > 0:
		if b > checkedMax/a || b < checkedMin/a {
			return 0, false
		}
	case a < -1:
		if b < checkedMax/a || b > checkedMin/a {
			return 0, false
		}
	case a == -1 && b == checkedMin:
		return 0, false
	}
	return a * b, true
}

func checkedTerm(sum, a, b int64) (int64, bool) {
	switch a {
	case 0:
		return sum, true
	case 1:
		return checkedSum(sum, b)
	case -1:
		return checkedDiff(sum, b)
	}
	p, ok := checkedProduct(a, b)
	if !ok {
		return 0, false
	}
	return checkedSum(sum, p)
}

func checkedDot(row []int64, x *checkedVec, d int) (int64, bool) {
	sum := row[d]
	for j, c := range row[:d] {
		if c == 0 || x[j] == 0 {
			continue
		}
		var ok bool
		sum, ok = checkedTerm(sum, c, x[j])
		if !ok {
			return 0, false
		}
	}
	return sum, true
}

// Only original steps use this bound. Even the absolute row sum including
// its constant is at most 10^6 * (1 + 16 * 2^39) for a small input.
func checkedLiteral(x *checkedVec, schedule [][][]int64, ticks, d int) bool {
	var out checkedVec
	for index := 0; ticks > 0; ticks-- {
		step := schedule[index]
		index++
		if index == len(schedule) {
			index = 0
		}
		small := true
		for _, v := range x[:d] {
			if v < -1<<39 || v > 1<<39 {
				small = false
				break
			}
		}
		for i, row := range step {
			if small {
				sum := row[d]
				for j, c := range row[:d] {
					sum += c * x[j]
				}
				out[i] = sum
			} else {
				v, ok := checkedDot(row, x, d)
				if !ok {
					return false
				}
				out[i] = v
			}
		}
		*x = out
	}
	return true
}

// Form one row of outer(inner(x)). The constant has its own final column.
func checkedCompose(out *[17]int64, outer []int64, inner *checkedAffine, d int) bool {
	clear(out[:d])
	out[d] = outer[d]
	for k, a := range outer[:d] {
		if a == 0 {
			continue
		}
		for j, b := range inner[k][:d+1] {
			if b == 0 {
				continue
			}
			v, ok := checkedTerm(out[j], a, b)
			if !ok {
				return false
			}
			out[j] = v
		}
	}
	return true
}

func checkedPowers(x *checkedVec, schedule [][][]int64, n int64, d int) bool {
	p, tmp := new(checkedAffine), new(checkedAffine)
	for i, row := range schedule[0] {
		copy(p[i][:], row)
	}
	for _, step := range schedule[1:] {
		for i, row := range step {
			if !checkedCompose(&tmp[i], row, p, d) {
				return false
			}
		}
		p, tmp = tmp, p
	}

	var out checkedVec
	for {
		if n&1 != 0 {
			for i := 0; i < d; i++ {
				v, ok := checkedDot(p[i][:], x, d)
				if !ok {
					return false
				}
				out[i] = v
			}
			*x = out
		}
		n >>= 1
		if n == 0 {
			return true
		}
		for i := 0; i < d; i++ {
			if !checkedCompose(&tmp[i], p[i][:], p, d) {
				return false
			}
		}
		p, tmp = tmp, p
	}
}

// Check b-a = F(b)-F(a). The linear part of the period F then fixes
// this displacement, so every later pair stays exactly as far apart.
func checkedShift(shift, a, fa, b, fb *checkedVec, d int) bool {
	for j := 0; j < d; j++ {
		v, ok := checkedDiff(b[j], a[j])
		if !ok {
			return false
		}
		want, ok := checkedSum(fa[j], v)
		if !ok || want != fb[j] {
			return false
		}
		shift[j] = v
	}
	return true
}

// Add the displacement in two equal parts and at most one extra step.
// This permits a total translation wider than int64 when both endpoints fit.
func checkedTranslate(x, shift *checkedVec, cycles int64, d int) bool {
	for j, delta := range shift[:d] {
		half, ok := checkedProduct(delta, cycles/2)
		if !ok {
			return false
		}
		v, ok := checkedSum(x[j], half)
		if !ok {
			return false
		}
		v, ok = checkedSum(v, half)
		if !ok {
			return false
		}
		if cycles&1 != 0 {
			v, ok = checkedSum(v, delta)
			if !ok {
				return false
			}
		}
		x[j] = v
	}
	return true
}

func checkedPeriods(x *checkedVec, schedule [][][]int64, n int64, d int) bool {
	var base, next, shift checkedVec
	var anchor int64
	// Checkpoints at 0, 1, 3, 7, ... let the probe forget transient states.
	limit := min(n, int64(32))
	for i := int64(0); i < limit; i++ {
		before := *x
		if !checkedLiteral(x, schedule, len(schedule), d) {
			return false
		}
		if i+1 == n {
			return true
		}
		if i > 0 && checkedShift(&shift, &base, &next, &before, x, d) {
			span := i - anchor
			cycles, tail := (n-anchor)/span, (n-anchor)%span
			if tail == 0 {
				*x = base
			} else {
				*x = next
				if !checkedLiteral(x, schedule, int(tail-1)*len(schedule), d) {
					return false
				}
			}
			return checkedTranslate(x, &shift, cycles, d)
		}
		if i&(i+1) == 0 {
			anchor, base, next = i, before, *x
		}
	}
	return checkedPowers(x, schedule, n-limit, d)
}

// Try returns an exact, independently owned result or nil, false if the
// checked computation cannot certify it with signed 64-bit arithmetic.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	d := len(state)
	var x checkedVec
	copy(x[:], state)
	if ticks > 64 {
		width := int64(len(schedule))
		if !checkedPeriods(&x, schedule, ticks/width, d) {
			return nil, false
		}
		ticks %= width
	}
	if !checkedLiteral(&x, schedule, int(ticks), d) {
		return nil, false
	}
	out := make([]int64, d)
	copy(out, x[:d])
	return out, true
}
