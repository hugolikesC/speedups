//! A scalar walk with a growing positive modulus.
//!
//! Match exactly two updates, one advancing an index and the other taking
//! (value + stride) % (index + offset). Either order or a simultaneous
//! return is allowed. All three increments must use only unchanged fields
//! and constants. No additional statements are ignored.
//!
//! A run with no wrap is linear. Solve both inequalities for its exact
//! length, then evaluate the next exceptional numerator and its remainder.
//! Thus work is bounded by the number of wraps plus one, with constant
//! extra space. An exhausted budget or failed check always declines.

use crate::reader::{Expr, Rule, Stmt};

fn same(e: &Expr, key: &str) -> bool {
    matches!(e,Expr::Var(name) if name == key)
}

struct Fixed<'a> {
    keys: &'a [String],
    state: &'a [i64],
    changing: [usize; 2],
}

impl Fixed<'_> {
    // Check even subexpressions that cancel. The reader represents the
    // minimum signed literal as negation of an unsigned decimal string.
    fn scalar(&self, e: &Expr) -> Option<i64> {
        match e {
            Expr::Int(s) => s.parse().ok(),
            Expr::Neg(x) => match &**x {
                Expr::Int(s) => format!("-{s}").parse().ok(),
                _ => self.scalar(x)?.checked_neg(),
            },
            Expr::Var(s) => {
                let i = self.keys.iter().position(|k| k == s)?;
                (!self.changing.contains(&i)).then_some(self.state[i])
            }
            Expr::Binary(op, x, y) => {
                let (a, b) = (self.scalar(x)?, self.scalar(y)?);
                match op.as_str() {
                    "+" => a.checked_add(b),
                    "-" => a.checked_sub(b),
                    "*" => a.checked_mul(b),
                    _ => None,
                }
            }
            _ => None,
        }
    }

    // Subtracting MIN is a single checked subtraction. Its mathematical
    // displacement can exceed i64 even when the result is representable.
    fn shift(&self, field: usize, e: &Expr) -> Option<i128> {
        let key = &self.keys[field];
        match e {
            Expr::Binary(op, x, y) if op == "+" && same(x, key) => {
                Some(i128::from(self.scalar(y)?))
            }
            Expr::Binary(op, x, y) if op == "+" && same(y, key) => {
                Some(i128::from(self.scalar(x)?))
            }
            Expr::Binary(op, x, y) if op == "-" && same(x, key) => {
                Some(-i128::from(self.scalar(y)?))
            }
            _ if same(e, key) => Some(0),
            _ => None,
        }
    }
}

// The caller supplies at most 10^8 ticks and displacements of magnitude
// <= 2^63. Even full-length products and differences fit comfortably in i128.
fn advance(
    start: i64,
    stride: i128,
    mut modulus: i128,
    growth: i128,
    mut left: i128,
    mut budget: i128,
) -> Option<i64> {
    let last = modulus + (left - 1) * growth;
    if growth <= 0 || modulus < 1 || last > i128::from(i64::MAX) {
        return None;
    }
    // After the first tick every state is in [0,last). Its net motion
    // is at most last-1. One wrap can compensate at most |stride|+last-1
    // of the drift. Reject dense walks before spending the event budget.
    let magnitude = stride.abs();
    if (left - 1) * magnitude > last - 1 + budget * (magnitude + last - 1) {
        return None;
    }
    let mut v = i128::from(start);
    while left > 0 {
        let next = v + stride;
        if (0..modulus).contains(&next) {
            // At offset j the numerator is next+j*stride. With no wrap
            // it lies in [0,modulus+j*growth), hence each addition fits
            // i64. Only one endpoint constraint can tighten as j increases.
            let run = if stride < 0 {
                left.min(1 + next / (-stride))
            } else if stride > growth {
                left.min(1 + (modulus - 1 - next) / (stride - growth))
            } else {
                left
            };
            v += run * stride;
            modulus += run * growth;
            left -= run;
            if left == 0 {
                break;
            }
        }
        if budget == 0 {
            return None;
        }
        budget -= 1;
        // A small remainder must never conceal an overflowing numerator.
        let raw = i64::try_from(v + stride).ok()?;
        v = i128::from(raw.rem_euclid(i64::try_from(modulus).ok()?));
        modulus += growth;
        left -= 1;
    }
    i64::try_from(v).ok()
}

/// Supply a validated numeric step and an actual starting state. On None
/// the original execution path can proceed from the unchanged state.
pub fn collapse(rule: &Rule, state: &[i64], ticks: usize) -> Option<Vec<i64>> {
    if !(256..=100_000_000).contains(&ticks)
        || !(2..=16).contains(&state.len())
        || rule.params.len() != state.len()
    {
        return None;
    }
    let (Stmt::Return(results), body) = rule.body.split_last()? else {
        return None;
    };
    if body.len() > 2 || results.len() != state.len() {
        return None;
    }
    let mut writes = [None; 16];
    for (pos, stmt) in body.iter().enumerate() {
        let Stmt::Set(key, e) = stmt else {
            return None;
        };
        let slot = rule.params.iter().position(|s| s == key)?;
        if writes[slot].replace((pos, e)).is_some() {
            return None;
        }
    }
    // All return expressions read the same state after the body.
    for (slot, e) in results.iter().enumerate() {
        if !same(e, &rule.params[slot]) && writes[slot].replace((body.len(), e)).is_some() {
            return None;
        }
    }
    let mut walk = None;
    let mut index = None;
    for (slot, write) in writes.into_iter().enumerate() {
        if let Some((pos, e)) = write {
            match e {
                Expr::Binary(op, num, den) if op == "%" => {
                    if walk.replace((slot, pos, num, den)).is_some() {
                        return None;
                    }
                }
                _ => {
                    if index.replace((slot, pos, e)).is_some() {
                        return None;
                    }
                }
            }
        }
    }
    let (v, vpos, num, den) = walk?;
    let (i, ipos, step) = index?;
    let fixed = Fixed {
        keys: &rule.params,
        state,
        changing: [v, i],
    };
    let growth = fixed.shift(i, step)?;
    let stride = fixed.shift(v, num)?;
    let offset = fixed.shift(i, den)?;
    let n = ticks as i128;
    let initial = i128::from(state[i]);
    // The index is monotone, so checking its final write proves all
    // intermediate writes. An earlier assignment shifts the first modulus.
    let end = i64::try_from(initial + n * growth).ok()?;
    let modulus = initial + offset + if ipos < vpos { growth } else { 0 };
    let value = advance(
        state[v],
        stride,
        modulus,
        growth,
        n,
        (n / 8).clamp(128, 8192),
    )?;
    let mut out = state.to_vec();
    out[v] = value;
    out[i] = end;
    Some(out)
}

#[cfg(test)]
mod tests {
    use super::{advance, collapse, Rule};
    use crate::interpreter::Interpreter;
    use crate::reader::read_rules;

    fn rule(args: &str, body: &str) -> Rule {
        let zeros = vec!["0"; args.split(',').count()].join(",");
        let src = format!(
            "def initial(seed):\n    return {zeros},\ndef step({args}):\n    {}\n",
            body.replace('\n', "\n    ")
        );
        read_rules(&src).unwrap().step
    }

    #[test]
    fn brute_force_matches_signed_runs() {
        for start in [-900, -1, 0, 9, 155] {
            for stride in [-91, -12, -1, 0, 1, 2, 5, 37, 125] {
                for first in [1, 7, 101] {
                    for growth in [1, 4] {
                        let mut value = i128::from(start);
                        for n in 1..=315 {
                            let m = first + (n - 1) * growth;
                            value = (value + stride) % m;
                            if value < 0 {
                                value += m;
                            }
                            if [1, 2, 9, 73, 315].contains(&n) {
                                assert_eq!(
                                    advance(start, stride, first, growth, n, n),
                                    Some(value as i64)
                                );
                            }
                        }
                    }
                }
            }
        }
    }

    #[test]
    fn lowered_order_and_tick_limit() {
        for k in [2, 3, 11, 24] {
            let r = rule(
                "s,j",
                &format!("s = (s + ({k})) % (j+1)\nj += 1\nreturn s,j,"),
            );
            let n = 8193;
            let mut s = 0;
            for m in 1..=n {
                s = (s + k) % m;
            }
            assert_eq!(collapse(&r, &[0, 0], n as usize), Some(vec![s, n]));
        }
        // With increment two the residue resets at each power of two.
        let r = rule("v,i", "return (v+2)%(i+1),i+1");
        let n = 100_000_000i64;
        assert_eq!(
            collapse(&r, &[0, 0], n as usize),
            Some(vec![2 * (n - (1 << n.ilog2())), n])
        );
    }

    #[test]
    fn index_before_walk_and_simultaneous_return() {
        for (body, k) in [
            ("i += step\nv = (k+v)%i\nreturn i,v,k,step", -11),
            ("return i+step,(v-k)%(step+i),k,step", 11),
            ("v = (v+k)%(i-2)\nreturn i+step,v,k,step", 9),
        ] {
            let r = rule("i,v,k,step", body);
            let mut vm = Interpreter::new(&r, 4, 4).unwrap();
            let start = [4, -19, k, 3];
            let mut exact = start.to_vec();
            for _ in 0..513 {
                exact = vm.run(&exact).unwrap();
            }
            assert_eq!(collapse(&r, &start, 513), Some(exact));
        }
    }

    #[test]
    fn overflow_before_remainder_and_late_bounds() {
        let r = rule("v,i,k,d", "return (v+k)%(i+d),i+1,k,d");
        let hi = i64::MAX;
        assert!(collapse(&r, &[hi - 1, 0, 2, 1], 256).is_none());
        // First 255 additions are valid. The last numerator exceeds MAX.
        assert!(collapse(&r, &[hi - 767, hi - 256, 3, 1], 256).is_none());
        assert!(collapse(&r, &[0, hi - 256, 1, 2], 256).is_none());
        assert!(collapse(&r, &[0, hi - 255, 1, 0], 256).is_none());
        assert!(collapse(&r, &[0, 0, 1, 0], 256).is_none());
        assert_eq!(advance(i64::MIN, 1i128 << 63, 1, 1, 1, 1), Some(0));
        assert_eq!(advance(i64::MIN, 1i128 << 63, 1, 1, 2, 2), None);
    }

    #[test]
    fn costly_or_unproved_walks_decline() {
        let dense = rule("x,i", "return (x+1000000000)%(i+1),i+1");
        assert!(collapse(&dense, &[0, 0], 100_000_000).is_none());
        assert_eq!(advance(0, 2, 1, 1, 20, 1), None);
        for body in [
            "x = (x+2)%(i+1)\nreturn x+1,i+1",
            "i += 1\nreturn (x+2)%i,i+1",
            "dead = 1//i\nreturn (x+2)%(i+1),i+1",
            "return (x+i)%(i+1),i+1",
            "return (x+2)%(i+x),i+1",
            "return (x+2)%(i+1),i-1",
            "return (x+2)%(i+1),i+x",
            "return (x + ((9223372036854775807+1)-1))%(i+1),i+1",
            "return (x+1)%(i+1) if i else 0,i+1",
        ] {
            assert!(
                collapse(&rule("x,i", body), &[0, 0], 256).is_none(),
                "{body}"
            );
        }
    }
}
