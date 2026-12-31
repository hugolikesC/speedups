package engine

// Only the active d coordinates and d+1 columns participate in arithmetic.
type vector [16]int64
type matrix [16][17]int64

func checkedAdd(a, b int64) (int64, bool) {
	v := a + b
	return v, (a^v)&(b^v) >= 0
}

func checkedSub(a, b int64) (int64, bool) {
	v := a - b
	return v, (a^b)&(a^v) >= 0
}

// Compute s + a*b. Turn a negative unit into a checked subtraction,
// including when its partner is the smallest signed integer.
func addProduct(s, a, b int64) (int64, bool) {
	if a == 0 || b == 0 {
		return s, true
	}
	if a == 1 {
		return checkedAdd(s, b)
	}
	if a == -1 {
		return checkedSub(s, b)
	}
	if b == -1 {
		return checkedSub(s, a)
	}
	p := a * b
	// Signed 32-bit factors fit directly. Otherwise the nonzero divisor
	// cannot be -1 here, so exact division detects every wrapped product.
	if (a != int64(int32(a)) || b != int64(int32(b))) && p/a != b {
		return 0, false
	}
	return checkedAdd(s, p)
}

func dot(row []int64, x *vector, d int) (int64, bool) {
	sum := row[d]
	for j, coefficient := range row[:d] {
		if coefficient == 0 || x[j] == 0 {
			continue
		}
		v, ok := addProduct(sum, coefficient, x[j])
		if !ok {
			return 0, false
		}
		sum = v
	}
	return sum, true
}

// Walk a bounded prefix. Distinct read and write buffers keep the update
// simultaneous. The input coefficient bound applies only to raw steps.
func walk(x *vector, schedule [][][]int64, steps, d int) bool {
	var scratch vector
	in, out := x, &scratch
	phase := 0
	for t := 0; t < steps; t++ {
		small := true
		for _, v := range in[:d] {
			if v < -1<<39 || v > 1<<39 {
				small = false
				break
			}
		}
		if small {
			// 16 * 10^6 * 2^39 + 10^6 < 2^63 bounds every partial sum.
			for i, row := range schedule[phase] {
				s := row[d]
				for j, w := range row[:d] {
					s += w * in[j]
				}
				out[i] = s
			}
		} else {
			for i, row := range schedule[phase] {
				value, ok := dot(row, in, d)
				if !ok {
					return false
				}
				out[i] = value
			}
		}
		in, out = out, in
		phase++
		if phase == len(schedule) {
			phase = 0
		}
	}
	if in != x {
		*x = *in
	}
	return true
}

// A period map F has consecutive differences D[t+1] = A D[t] for its
// linear part A. Equal differences therefore repeat forever. On a miss
// or an unsafe shortcut leave x untouched for binary powering.
func repeating(x *vector, schedule [][][]int64, periods int64, d int) bool {
	var states [6]vector
	var delta [5]vector
	states[0] = *x
	for t := 0; t < len(delta); t++ {
		states[t+1] = states[t]
		if !walk(&states[t+1], schedule, len(schedule), d) {
			return false
		}
		for j := 0; j <= t; j++ {
			if states[t+1] == states[j] {
				phase := (periods - int64(j)) % int64(t+1-j)
				*x = states[j+int(phase)]
				return true
			}
		}
		for k := 0; k < d; k++ {
			diff, ok := checkedSub(states[t+1][k], states[t][k])
			if !ok {
				return false
			}
			delta[t][k] = diff
		}
		for j := 0; j < t; j++ {
			if delta[t] != delta[j] {
				continue
			}
			remaining, width := periods-int64(j), int64(t-j)
			laps, phase := remaining/width, remaining%width
			answer := states[j+int(phase)]
			for k := 0; k < d; k++ {
				shift, ok := checkedSub(states[t][k], states[j][k])
				if !ok {
					return false
				}
				answer[k], ok = addProduct(answer[k], laps, shift)
				if !ok {
					return false
				}
			}
			*x = answer
			return true
		}
	}
	return false
}

// Substitute the earlier transformation into a later row, including its
// constant. Each nonzero coefficient selects one row of the earlier map.
func composeRow(dst []int64, later []int64, earlier *matrix, d int) bool {
	clear(dst[:d])
	dst[d] = later[d]
	for j, weight := range later[:d] {
		if weight == 0 {
			continue
		}
		for k, v := range earlier[j][:d+1] {
			if v == 0 {
				continue
			}
			result, ok := addProduct(dst[k], weight, v)
			if !ok {
				return false
			}
			dst[k] = result
		}
	}
	return true
}

func power(x *vector, schedule [][][]int64, periods int64, d int) bool {
	var left, right matrix
	current, scratch := &left, &right
	for i, row := range schedule[0] {
		copy(current[i][:d+1], row)
	}
	for _, step := range schedule[1:] {
		for i, row := range step {
			if !composeRow(scratch[i][:d+1], row, current, d) {
				return false
			}
		}
		current, scratch = scratch, current
	}

	for {
		if periods&1 != 0 {
			var next vector
			for i := 0; i < d; i++ {
				v, ok := dot(current[i][:d+1], x, d)
				if !ok {
					return false
				}
				next[i] = v
			}
			if next == *x {
				// All remaining selected powers are iterates of this map.
				return true
			}
			*x = next
		}
		periods >>= 1
		if periods == 0 {
			return true
		}
		for i := 0; i < d; i++ {
			if !composeRow(scratch[i][:d+1], current[i][:d+1], current, d) {
				return false
			}
		}
		current, scratch = scratch, current
	}
}

// Try advances a validated affine schedule or requests an exact fallback.
func Try(state []int64, schedule [][][]int64, ticks int64) ([]int64, bool) {
	if ticks == 0 {
		return append([]int64(nil), state...), true
	}
	d := len(state)
	var x vector
	copy(x[:], state)
	length := int64(len(schedule))
	periods, rest := ticks/length, ticks%length
	if periods <= 5 {
		// At most 95 raw steps under the schedule length limit.
		rest = ticks
	} else if !repeating(&x, schedule, periods, d) && !power(&x, schedule, periods, d) {
		// A large coefficient can multiply a field that stays zero.
		// Retry a short trajectory from scratch if powering failed.
		if ticks > 256 {
			return nil, false
		}
		copy(x[:d], state)
		rest = ticks
	}
	if rest != 0 && !walk(&x, schedule, int(rest), d) {
		return nil, false
	}
	return append([]int64(nil), x[:d]...), true
}
