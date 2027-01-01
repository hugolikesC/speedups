//! Sum straight-line strided loops without sampling them.
//!
//! Each state field is unchanged or has a single self-addition/subtraction.
//! A stride is proved from untouched inputs only. The remaining counters
//! are absent from the expression environment, so their only permitted
//! read is the implicit self-read in that update. Temporaries and stride
//! writes are evaluated in order. Return expressions see the same snapshot.
//!
//! Every ordinary expression is affine on tick indices 0..n. Checking each
//! node at both endpoints therefore proves all its intermediates fit i64.
//! A terminal floor or remainder is summarized separately. A monotone
//! sequence of increments has at most one sign change, so its running total
//! has extrema only at the ends or that change. Remainders have fixed sign.
//! Any failed proof leaves normal checked execution to the caller.

use crate::reader::{Expr, Rule, Stmt};
use std::collections::BTreeMap;

// Sum floor((a*k + b)/m) for 0 <= k < n and positive m. First remove
// integer parts. For each positive height h, count columns reaching h.
// With n*a+b = q*m+r, their lengths in reverse order are
// floor((m*j+r)/a) for 0 <= j < q. A zero slope gives q=0.
// The reduced modulus decreases as in Euclid's algorithm. n never grows.
// Here n <= 10^8, |a| < 2^64, |b|,m <= 2^63. Even summing 130 rounds
// of n^2*2^64 in absolute value fits i128.
fn floors(mut n: i128, mut a: i128, mut b: i128, mut m: i128) -> i128 {
    let mut total = 0;
    loop {
        total += n * (n - 1) / 2 * a.div_euclid(m) + n * b.div_euclid(m);
        a = a.rem_euclid(m);
        b = b.rem_euclid(m);
        let extent = a * n + b;
        if extent < m {
            return total;
        }
        n = extent / m;
        b = extent % m;
        std::mem::swap(&mut a, &mut m);
    }
}

#[derive(Clone, Copy)]
enum Value {
    Line(i64, i64),     // first and last input ticks
    Totals(i128, i128), // full sum and sum at the sign change
}
use Value::{Line, Totals};

impl Value {
    fn line(self) -> Option<(i64, i64)> {
        match self {
            Line(x, y) => Some((x, y)),
            Totals(..) => None,
        }
    }

    fn scalar(self) -> Option<i64> {
        let (x, y) = self.line()?;
        (x == y).then_some(x)
    }

    fn advance(self, start: i64, sign: i128, n: i128) -> Option<i64> {
        let (sum, turning) = match self {
            Line(x, y) => sums(x, y, 1, false, n),
            Totals(s, t) => (s, t),
        };
        let apply = |amount| i64::try_from(i128::from(start) + sign * amount).ok();
        apply(turning)?;
        apply(sum)
    }
}

fn sums(x: i64, y: i64, d: i64, rem: bool, n: i128) -> (i128, i128) {
    // Flip both operands for a negative divisor. This negates the remainder.
    let sign = i128::from(d.signum());
    let m = i128::from(d).abs();
    let b = sign * i128::from(x);
    let a = (sign * i128::from(y) - b) / (n - 1).max(1);
    let sum = floors(n, a, b, m);
    if rem {
        let raw = n * b + n * (n - 1) / 2 * a;
        // m*sum is raw minus at most n*(m-1) in nonnegative residues.
        return (sign * (raw - m * sum), 0);
    }
    let turn = if a > 0 {
        -b.div_euclid(a) // first nonnegative numerator
    } else if a < 0 {
        b.div_euclid(-a) + 1 // first negative numerator
    } else {
        0
    };
    (sum, floors(turn.clamp(0, n), a, b, m))
}

// For positive increasing d(j)=d+c*j, successive ratios w(j)/d(j)
// differ by a fixed signed determinant over d(j)*d(j+1). Their direction
// is constant and their step magnitude decreases. While it is >=1, each
// tick changes the floor. Afterwards each change is exactly one unit.
// Count all bands in O(log n), even if almost every tick starts a new one.
fn count_bands(n: i128, w: i128, a: i128, d: i128, c: i128) -> Option<i128> {
    let det = ((w + a) * d).checked_sub(w * (d + c))?.checked_abs()?;
    let (mut lo, mut hi) = (0, n - 1);
    while lo < hi {
        let i = (lo + hi) / 2;
        let den = d + i * c;
        if den * (den + c) <= det {
            lo = i + 1;
        } else {
            hi = i;
        }
    }
    let floor = |i: i128| (w + a * i).div_euclid(d + c * i);
    Some(1 + lo + (floor(n - 1) - floor(lo)).abs())
}

// Share one budget across the entire rule, and one pair of results for
// a quotient and remainder of the same operands within this call only.
struct Bands {
    remaining: i128,
    recent: Option<([i64; 4], [Option<Value>; 2])>,
}

impl Bands {
    fn divide(&mut self, key: [i64; 4], rem: bool, n: i128) -> Option<Value> {
        if let Some((previous, pair)) = self.recent {
            if previous == key {
                return pair[usize::from(rem)];
            }
        }
        let [_, _, p, q] = key;
        if n < 2 || p == q || p == 0 || p.signum() != q.signum() {
            return None;
        }
        // Normalize to positive denominators, then walk from smaller to
        // larger. Reversing the order changes which prefix is the extremum.
        let sign = i128::from(p.signum());
        let [x, y, p, q] = key.map(|v| i128::from(v) * sign);
        let reverse = p > q;
        let (mut w, end_w, mut d, end_d) = if reverse { (y, x, q, p) } else { (x, y, p, q) };
        let a = (end_w - w) / (n - 1);
        let c = (end_d - d) / (n - 1);
        if c <= 0 || (n > self.remaining && count_bands(n, w, a, d, c)? > self.remaining) {
            return None;
        }

        let mut negative = w < 0;
        let (mut total, mut turn, mut residues) = (0, 0, 0);
        let mut fits = true;
        let mut left = n;
        while left > 0 {
            if self.remaining == 0 {
                return None;
            }
            self.remaining -= 1;
            let k = w.div_euclid(d);
            // An oversized quotient (MIN // -1) does not invalidate MIN % -1.
            fits &= i64::try_from(k).is_ok();
            if (w < 0) != negative {
                turn = total;
                negative = !negative;
            }

            // k is valid exactly while 0 <= r+j*step < d+j*c. Only
            // one inequality can tighten. |k|,d,c <= 2^63 and |a| < 2^64,
            // so products, differences and the division limits fit i128.
            let r = w - k * d;
            let step = a - k * c;
            let take = if step < 0 {
                left.min(1 + r / (-step))
            } else if step > c {
                left.min(1 + (d - 1 - r) / (step - c))
            } else {
                left
            };
            // Both residual endpoints are in [0, 2^63). Every partial
            // sum of actual residues or quotients is bounded by n*2^63.
            let last = r + (take - 1) * step;
            residues += take * (r + last) / 2;
            total += take * k;
            left -= take;
            if left != 0 {
                w += take * a;
                d += take * c;
            }
        }
        let prefix = if reverse { total - turn } else { turn };
        let pair = [
            fits.then_some(Totals(total, prefix)),
            Some(Totals(sign * residues, 0)),
        ];
        self.recent = Some((key, pair));
        pair[usize::from(rem)]
    }
}

type Scope<'a> = BTreeMap<&'a str, Value>;

fn eval(e: &Expr, env: &Scope<'_>, n: i128, bands: &mut Bands) -> Option<Value> {
    let scalar = |x| Some(Line(x, x));
    match e {
        Expr::Int(text) => scalar(text.parse().ok()?),
        Expr::Var(name) => env.get(name.as_str()).copied(),
        Expr::Neg(x) => {
            if let Expr::Int(text) = &**x {
                return scalar(format!("-{text}").parse().ok()?);
            }
            let (a, b) = eval(x, env, n, bands)?.line()?;
            Some(Line(a.checked_neg()?, b.checked_neg()?))
        }
        Expr::Binary(op, left, right) => {
            let (x, y) = eval(left, env, n, bands)?.line()?;
            let (p, q) = eval(right, env, n, bands)?.line()?;
            match op.as_str() {
                "+" => Some(Line(x.checked_add(p)?, y.checked_add(q)?)),
                "-" => Some(Line(x.checked_sub(p)?, y.checked_sub(q)?)),
                "*" if x == y || p == q => Some(Line(x.checked_mul(p)?, y.checked_mul(q)?)),
                "//" | "%" if p != q => bands.divide([x, y, p, q], op == "%", n),
                "//" | "%" if p != 0 => {
                    let rem = op == "%";
                    // MIN % -1 is zero. MIN // -1 cannot fit a signed result.
                    if !rem && p == -1 && x.min(y) == i64::MIN {
                        return None;
                    }
                    if x == y {
                        return scalar(i64::try_from(sums(x, y, p, rem, 1).0).ok()?);
                    }
                    let (s, t) = sums(x, y, p, rem, n);
                    Some(Totals(s, t))
                }
                _ => None,
            }
        }
        _ => None,
    }
}

fn same(e: &Expr, key: &str) -> bool {
    matches!(e, Expr::Var(s) if s == key)
}

fn delta<'a>(e: &'a Expr, key: &str) -> Option<(&'a Expr, i128)> {
    match e {
        Expr::Binary(op, a, b) if op == "+" && same(a, key) => Some((b, 1)),
        Expr::Binary(op, a, b) if op == "+" && same(b, key) => Some((a, 1)),
        Expr::Binary(op, a, b) if op == "-" && same(a, key) => Some((b, -1)),
        _ => None,
    }
}

/// For a validated rule and its actual starting state. No tick is executed.
/// Constant divisors use Euclid. Moving divisors share a bounded number
/// of bands. A logarithmic preflight rejects expensive cases.
pub fn collapse(rule: &Rule, state: &[i64], ticks: usize) -> Option<Vec<i64>> {
    let keys = &rule.params;
    let (Stmt::Return(output), body) = rule.body.split_last()? else {
        return None;
    };
    if !(1..=16).contains(&state.len())
        || state.len() != keys.len()
        || output.len() != keys.len()
        || body.len() > 256
        || !(1..=100_000_000).contains(&ticks)
    {
        return None;
    }
    let n = ticks as i128;
    let index = |key: &str| keys.iter().position(|s| s == key);
    let mut updates = [None; 16];
    for stmt in body {
        let Stmt::Set(name, expr) = stmt else {
            return None;
        };
        if let Some(i) = index(name) {
            if updates[i].replace(delta(expr, name)?).is_some() {
                return None;
            }
        }
    }
    let mut fixed = Scope::new();
    for (i, key) in keys.iter().enumerate() {
        if !same(&output[i], key) && updates[i].replace(delta(&output[i], key)?).is_some() {
            return None;
        }
        if updates[i].is_none() {
            fixed.insert(key.as_str(), Line(state[i], state[i]));
        }
    }
    let mut bands = Bands {
        remaining: (n / 4).clamp(512, 32_768),
        recent: None,
    };
    let mut env = fixed.clone();
    for (i, key) in keys.iter().enumerate() {
        if let Some((expr, sign)) = updates[i] {
            if let Some(stride) = eval(expr, &fixed, n, &mut bands).and_then(Value::scalar) {
                let last = i128::from(state[i]) + (n - 1) * sign * i128::from(stride);
                env.insert(key.as_str(), Line(state[i], i64::try_from(last).ok()?));
            }
        }
    }

    let accumulate = |i: usize, scope: &Scope<'_>, bands: &mut Bands| {
        let (expr, sign) = updates[i]?;
        eval(expr, scope, n, bands)?.advance(state[i], sign, n)
    };
    let mut answer = state.to_vec();
    for stmt in body {
        let Stmt::Set(key, expr) = stmt else {
            return None;
        };
        if let Some(i) = index(key) {
            if !env.contains_key(key.as_str()) {
                answer[i] = accumulate(i, &env, &mut bands)?;
                continue;
            }
        }
        // Evaluate even dead temporaries. A stride assignment here moves
        // both endpoints by the proven constant, including the final update.
        env.insert(key.as_str(), eval(expr, &env, n, &mut bands)?);
    }
    for (i, key) in keys.iter().enumerate() {
        if env.contains_key(key.as_str()) {
            answer[i] = eval(&output[i], &env, n, &mut bands)?.line()?.1;
        } else if !same(&output[i], key) {
            answer[i] = accumulate(i, &env, &mut bands)?;
        }
    }
    Some(answer)
}

#[cfg(test)]
mod tests {
    use super::{collapse, Rule};
    use crate::interpreter::Interpreter;
    use crate::reader::read_rules;

    fn rule(names: &str, body: &str) -> Rule {
        let zeros = vec!["0"; names.split(',').count()].join(",");
        let src = format!(
            "def initial(seed):\n    return {zeros},\ndef step({names}):\n    {}\n",
            body.replace('\n', "\n    ")
        );
        read_rules(&src).unwrap().step
    }

    #[test]
    fn signed_floor_and_remainder_match_single_steps() {
        let r = rule("s,t,i,d,stride",
            "length = -7 + i * 3\ns += length // d\nt -= length % d\ni += stride\nreturn s,t,i,d,stride");
        let mut vm = Interpreter::new(&r, 5, 5).unwrap();
        for stride in [-8, -1, 0, 1, 11] {
            for d in [i64::MIN, -21, -1, 1, 2, 9, i64::MAX] {
                // Keep the accumulator in range for very large divisors.
                let limit = if d == i64::MIN || d == i64::MAX {
                    1
                } else {
                    47
                };
                let start = [0, 0, -2 * stride, d, stride];
                let mut exact = start.to_vec();
                for n in 1..=limit {
                    exact = vm.run(&exact).unwrap();
                    assert_eq!(collapse(&r, &start, n), Some(exact.clone()));
                }
            }
        }
    }

    #[test]
    fn complete_residue_blocks_at_tick_limit() {
        let r = rule(
            "q,r,k",
            "width = 900 + k*7\nq += width // 100\nr += width % 100\nk += 1\nreturn q,r,k",
        );
        // Each block visits all 100 residues once.
        let n = 100_000_000i64;
        let rem = n / 100 * 4950;
        let total = 900 * n + 7 * n * (n - 1) / 2;
        assert_eq!(
            collapse(&r, &[0, 0, 0], n as usize),
            Some(vec![(total - rem) / 100, rem, n])
        );
    }

    #[test]
    fn sequential_writes_and_simultaneous_return() {
        let r = rule(
            "x,y,a,b",
            "old = x\nx += 2\nv = y-x\na += v\nreturn x,y-3,a,(old+y)//-3+b",
        );
        let mut vm = Interpreter::new(&r, 4, 4).unwrap();
        let start = [-10, 45, 90, 0];
        let mut exact = start.to_vec();
        for _ in 0..113 {
            exact = vm.run(&exact).unwrap();
        }
        assert_eq!(collapse(&r, &start, 113), Some(exact));
    }

    #[test]
    fn both_internal_extrema_and_executed_intermediates_matter() {
        // The full sum is zero. The intermediate prefix reaches +/- 6.
        let r = rule("x,a,b", "return x+1,a + x//1,b - x");
        let (lo, hi) = (i64::MIN, i64::MAX);
        assert!(collapse(&r, &[-3, lo + 5, 0], 7).is_none());
        assert!(collapse(&r, &[-3, 0, hi - 5], 7).is_none());
        assert_eq!(
            collapse(&r, &[-3, lo + 6, hi - 6], 7),
            Some(vec![4, lo + 6, hi - 6])
        );
        let dead = rule("x", "dead = (x+2)-2\nreturn x+1,");
        assert!(collapse(&dead, &[hi - 2], 2).is_none());
        let last = rule("x", "return x+1,");
        assert!(collapse(&last, &[hi - 1], 2).is_none());
    }

    #[test]
    fn exceptional_divisors_and_wide_subtraction() {
        let r = rule("x,s,d", "return x+1,s + x % d,d");
        assert_eq!(
            collapse(&r, &[i64::MIN, 0, -1], 2),
            Some(vec![i64::MIN + 2, 0, -1])
        );
        assert!(collapse(&r, &[0, 0, 0], 2).is_none());
        let q = rule("x,s,d", "return x+1,s + x // d,d");
        assert!(collapse(&q, &[i64::MIN, 0, -1], 2).is_none());
        let sub = rule("a", "a -= -9223372036854775808\nreturn a,");
        assert_eq!(collapse(&sub, &[i64::MIN], 1), Some(vec![0]));
        assert!(collapse(&sub, &[i64::MIN], 2).is_none());
    }

    #[test]
    fn ambiguous_dependencies_fall_back() {
        for body in [
            "x += 1\nx -= 1\nreturn x,s",
            "x += 1\nreturn x+1,s",
            "x += 1\nreturn s,x",
            "if x < 9:\n    x += 1\nreturn x,s",
            "x += 1\ns += x\ndead = s//3\nreturn x,s",
            "tmp = s\ns += x\nreturn x+1,s",
            "return x+1,s + x*x",
        ] {
            assert!(
                collapse(&rule("x,s", body), &[1, 3], 53).is_none(),
                "{body}"
            );
        }
    }

    #[test]
    fn moving_divisors_match_checked_steps() {
        let r = rule(
            "x,d,s,t,dx,dd",
            "w = 17*x + 3000\ns += w//d\nt -= w%d\nreturn x+dx,d+dd,s,t,dx,dd",
        );
        let mut vm = Interpreter::new(&r, 6, 6).unwrap();
        for dx in [-11, 0, 7] {
            for sign in [-1, 1] {
                for (d, dd) in [(1, 1), (2, 7), (41, -1), (217, -4)] {
                    let start = [-180 - 16 * dx, sign * d, 7, -5, dx, sign * dd];
                    let mut actual = start.to_vec();
                    for n in 1..=41 {
                        actual = vm.run(&actual).unwrap();
                        assert_eq!(
                            collapse(&r, &start, n),
                            Some(actual.clone()),
                            "{start:?} n={n}"
                        );
                    }
                }
            }
        }
        // A former fallback now has a positive regression.
        let simple = rule("x,s", "return x+1,s + x//(x+1)");
        assert_eq!(collapse(&simple, &[1, 3], 53), Some(vec![54, 3]));
    }

    #[test]
    fn large_tail_and_small_divisor_prefix() {
        let r = rule(
            "i,a,b,c",
            "w = 17*i + 3000\nd = i+3\na += w//d\nb += w%d\nc += 37//(i+1)\ni += 1\nreturn i,a,b,c",
        );
        let n = 100_000_000i64;
        // Rewrite w as 17*d+2949. The residual quotient vanishes once d>2949.
        let a = 17 * n + (3..=2949).map(|d| 2949 / d).sum::<i64>();
        let b = (n - 2947) * 2949 + (3..=2949).map(|d| 2949 % d).sum::<i64>();
        let c = (1..=37).map(|d| 37 / d).sum::<i64>();
        assert_eq!(collapse(&r, &[0; 4], n as usize), Some(vec![n, a, b, c]));
    }

    #[test]
    fn variation_cannot_hide_prefix_overflow() {
        let r = rule("w,d,q,r,dw,dd", "return w+dw,d+dd,q+w//d,r-w//d,dw,dd");
        let (lo, hi) = (i64::MIN, i64::MAX);
        // Quotients [-2,1,2]. The final change +1 hides a dip to -2.
        assert!(collapse(&r, &[-2, 1, lo + 1, 0, 4, 1], 3).is_none());
        assert!(collapse(&r, &[-2, 1, 0, hi - 1, 4, 1], 3).is_none());
        // Reversing the same inputs makes the highest prefix +3.
        assert!(collapse(&r, &[6, 3, hi - 2, 0, -4, -1], 3).is_none());
        assert!(collapse(&r, &[6, 3, 0, lo + 2, -4, -1], 3).is_none());
        assert_eq!(
            collapse(&r, &[6, 3, hi - 3, lo + 3, -4, -1], 3),
            Some(vec![-6, 0, hi - 2, lo + 2, -4, -1])
        );
    }

    #[test]
    fn denominator_edges_and_unobserved_failures() {
        let r = rule("x,d,s", "return x,d+1,s + x%d");
        assert_eq!(
            collapse(&r, &[i64::MIN, -2, 0], 2),
            Some(vec![i64::MIN, 0, 0])
        );
        let q = rule("x,d,s", "ignored = x%d\nreturn x,d+1,s + x//d");
        assert!(collapse(&q, &[i64::MIN, -2, 0], 2).is_none());
        assert!(collapse(&q, &[3, -1, 0], 3).is_none());
        assert!(collapse(&r, &[7, 0, 0], 3).is_none());
        let crossed = rule("x,d", "return x + 9//d,d+2");
        assert!(collapse(&crossed, &[0, -1], 2).is_none());
        let unused = rule("i", "dead = 234//(i-1)\nreturn i+1,");
        assert!(collapse(&unused, &[0], 3).is_none());
        let wide = rule("d,s", "return d+1,s + 1//d");
        assert_eq!(
            collapse(&wide, &[i64::MIN, 0], 3),
            Some(vec![i64::MIN + 3, -3])
        );
    }

    #[test]
    fn exact_band_count_and_bounded_decline() {
        for (start, step) in [(-199, 2), (-1, 19), (0, 0), (1300, -5), (21, 7)] {
            for (d, c) in [(1, 1), (1, 7), (9, 3)] {
                let mut last = None;
                let mut count = 0;
                for k in 0..80i128 {
                    let q = (start + step * k).div_euclid(d + c * k);
                    count += i128::from(last != Some(q));
                    last = Some(q);
                    if k != 0 {
                        assert_eq!(super::count_bands(k + 1, start, step, d, c), Some(count));
                    }
                }
            }
        }
        let r = rule("i,s", "return i+1,s + 1000000000000000//(i+1)");
        assert!(collapse(&r, &[0, 0], 100_000_000).is_none());
    }
}
