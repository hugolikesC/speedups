package main

import "math/bits"

const limitAY int64 = 1000000000000000

// The bit for x^i y^j is at 4*(i+j)+j. Thus monomial multiplication
// adds bit positions and all degrees above three start at 16. A floor
// is syntax metadata and survives even when every coefficient vanishes.
type valueAY struct {
	c     [16]int64
	live  uint16
	floor bool
}

func (v *valueAY) putAY(k int, x int64) {
	v.c[k] = x
	if x == 0 {
		v.live &^= 1 << k
	} else {
		v.live |= 1 << k
	}
}

func (v *valueAY) addAY(w *valueAY, minus bool) bool {
	for m := w.live; m != 0; m &= m - 1 {
		k := bits.TrailingZeros16(m)
		x := w.c[k]
		if minus {
			x = -x
		}
		x += v.c[k]
		if x < -limitAY || x > limitAY {
			return false
		}
		v.putAY(k, x)
	}
	v.floor = v.floor || w.floor
	return true
}

func (v *valueAY) multiplyAY(w *valueAY) bool {
	rounded := v.floor || w.floor
	if v.live == 0 || w.live == 0 {
		*v = valueAY{floor: rounded}
		return true
	}
	// Only the two highest indices can contribute to their sum.
	// Their coefficient is nonzero, so this degree test is exact.
	if (bits.Len16(v.live)-1)+(bits.Len16(w.live)-1) >= 16 {
		return false
	}

	// Multiplication by one monomial just shifts the other mask and
	// scales its coefficients. No separate products can cancel here.
	var result valueAY
	result.floor = rounded
	if v.live&(v.live-1) == 0 || w.live&(w.live-1) == 0 {
		single, other := v, w
		if v.live&(v.live-1) != 0 {
			single, other = w, v
		}
		shift := bits.TrailingZeros16(single.live)
		scale := single.c[shift]
		bound := limitAY
		if magnitude := max(scale, -scale); magnitude > 1 {
			bound /= magnitude
		}
		result.live = other.live << shift
		for m := other.live; m != 0; m &= m - 1 {
			k := bits.TrailingZeros16(m)
			x := other.c[k]
			if x < -bound || x > bound {
				return false
			}
			result.c[k+shift] = x * scale
		}
		*v = result
		return true
	}
	var high [16]int64
	for m := v.live; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		a := v.c[i]
		for n := w.live; n != 0; n &= n - 1 {
			j := bits.TrailingZeros16(n)
			k, b := i+j, w.c[j]
			// Correct the unsigned product to its signed high word.
			// At most ten products of magnitude <=10^30 contribute
			// to any one coefficient. Their exact sum fits 128 bits.
			hi, lo := bits.Mul64(uint64(a), uint64(b))
			hi -= uint64((a >> 63) & b)
			hi -= uint64((b >> 63) & a)
			lo, carry := bits.Add64(uint64(result.c[k]), lo, 0)
			high[k] += int64(hi) + int64(carry)
			result.c[k] = int64(lo)
			result.live |= 1 << k
		}
	}
	for m := result.live; m != 0; m &= m - 1 {
		k := bits.TrailingZeros16(m)
		x := result.c[k]
		if high[k] != x>>63 || x < -limitAY || x > limitAY {
			return false
		}
		if x == 0 {
			result.live &^= 1 << k
		}
	}
	*v = result
	return true
}

func numberAY(s string, params map[string]int64) (int64, bool) {
	if len(s) == 0 {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		x, ok := params[s]
		return x, ok
	}
	if len(s) > 16 || len(s) > 1 && s[0] == '0' {
		return 0, false
	}
	var x int64
	for i := 0; i < len(s); i++ {
		digit := s[i] - '0'
		if digit > 9 {
			return 0, false
		}
		x = 10*x + int64(digit)
	}
	return x, x <= limitAY
}

// Consume exactly one token with any number of enclosing pairs.
// Both power and floor require this narrower right-hand grammar.
func singleAY(t []string) (string, []string) {
	n := 0
	for n < len(t) && t[n] == "(" {
		n++
	}
	if len(t) <= 2*n {
		return "", nil
	}
	for j := n + 1; j <= 2*n; j++ {
		if t[j] != ")" {
			return "", nil
		}
	}
	return t[n], t[2*n+1:]
}

func polyAY(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) > 320 {
		return Poly{}, false
	}
	// A delimiter stores only the parity of preceding minus signs.
	// The top value is the current operand. Each pending binary operator
	// owns exactly one lower slot. Reductions update that slot in place.
	// Each operator push consumes a token, so the depth is bounded.
	var operators [320]byte
	var first [4]valueAY
	values := first[:1]
	v := &values[0]
	depth := 0
	var out Poly
	closed := false
	for {
		negative := false
		if closed {
			depth--
			negative = operators[depth] == '~'
			closed = false
		} else {
			for len(tokens) > 0 && (tokens[0] == "+" || tokens[0] == "-") {
				if tokens[0] == "-" {
					negative = !negative
				}
				tokens = tokens[1:]
			}
			if len(tokens) == 0 {
				return Poly{}, false
			}
			word := tokens[0]
			tokens = tokens[1:]
			switch word {
			case "(":
				operators[depth] = '('
				if negative {
					operators[depth] = '~'
				}
				depth++
				continue
			case "x":
				v.putAY(4, 1)
			case "y":
				if !grid {
					return Poly{}, false
				}
				v.putAY(5, 1)
			default:
				x, ok := numberAY(word, params)
				if !ok {
					return Poly{}, false
				}
				v.putAY(0, x)
			}
		}
		// Power applies once to an atom, before its outer signs.
		if len(tokens) > 0 && tokens[0] == "**" {
			var exp string
			exp, tokens = singleAY(tokens[1:])
			if exp != "2" && exp != "3" {
				return Poly{}, false
			}
			base := *v
			if !v.multiplyAY(&base) || exp == "3" && !v.multiplyAY(&base) {
				return Poly{}, false
			}
		}
		if negative {
			for m := v.live; m != 0; m &= m - 1 {
				k := bits.TrailingZeros16(m)
				v.c[k] = -v.c[k]
			}
		}

		for {
			next := ""
			if len(tokens) > 0 {
				next = tokens[0]
			}
			// Reduce prior operators of equal or higher precedence,
			// stopping at the nearest unmatched opening parenthesis.
			for depth > 0 {
				op := operators[depth-1]
				if op == '(' || op == '~' || op != '*' && (next == "*" || next == "//") {
					break
				}
				leftIndex := len(values) - 2
				left := &values[leftIndex]
				if op == '*' {
					if !left.multiplyAY(v) {
						return Poly{}, false
					}
				} else if !left.addAY(v, op == '-') {
					return Poly{}, false
				}
				v = left
				values = values[:leftIndex+1]
				depth--
			}
			if len(tokens) == 0 {
				if depth != 0 {
					return Poly{}, false
				}
				c := &v.c
				out.C = [10]int64{c[0], c[4], c[5], c[8], c[9], c[10], c[12], c[13], c[14], c[15]}
				return out, true
			}
			tokens = tokens[1:]
			switch next {
			case "//":
				// Only the constant (bit 0) and x (bit 4) may survive.
				// v.floor covers just this numerator. out.D also tracks
				// independent occurrences elsewhere in the fragment.
				if grid || v.floor || v.live&^((1<<0)|(1<<4)) != 0 {
					return Poly{}, false
				}
				var name string
				name, tokens = singleAY(tokens)
				d, ok := numberAY(name, params)
				if !ok || d <= 0 {
					return Poly{}, false
				}
				a, b := v.c[4], v.c[0]
				if out.D != 0 && (out.A != a || out.B != b || out.D != d) {
					return Poly{}, false
				}
				out.A, out.B, out.D = a, b, d
				*v = valueAY{floor: true}
				v.putAY(5, 1)
				continue
			case "+", "-", "*":
				operators[depth] = next[0]
				depth++
				values = append(values, valueAY{})
				v = &values[len(values)-1]
			case ")":
				if depth == 0 {
					return Poly{}, false
				}
				closed = true
			default:
				return Poly{}, false
			}
			break
		}
	}
}
