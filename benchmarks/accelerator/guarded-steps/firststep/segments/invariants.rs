//! Bounds for the entry of every checked step, including the initial state.
//!
//! Abstract arithmetic encloses every *successful* i64 result. A failing
//! operation has no successor. Its own check must still be emitted unless
//! its input bounds prove it safe. These bounds are for loop parameters only.

use crate::reader::{Expr, Rule, Stmt};
use std::collections::BTreeMap;

type Interval = (i64, i64);
type Env<'a> = BTreeMap<&'a str, Interval>;
const TOP: Interval = (i64::MIN, i64::MAX);

fn hull(a: Interval, b: Interval) -> Interval {
    (a.0.min(b.0), a.1.max(b.1))
}

fn math(op: &str, a: Interval, b: Interval) -> Interval {
    let (l, h, p, q) = (
        i128::from(a.0),
        i128::from(a.1),
        i128::from(b.0),
        i128::from(b.1),
    );
    // Normalize the divisor in i128, including MIN // -1 and MIN % -1.
    let floor = |x: i128, y: i128| {
        if y > 0 {
            x.div_euclid(y)
        } else {
            (-x).div_euclid(-y)
        }
    };
    let corners =
        |x: i128, y: i128, z: i128, w: i128| (x.min(y).min(z).min(w), x.max(y).max(z).max(w));
    let (lo, hi) = match op {
        "+" => (l + p, h + q),
        "-" => (l - q, h - p),
        "*" => corners(l * p, l * q, h * p, h * q),
        // On a fixed side of zero each operand has its extrema at endpoints
        // for every fixed value of the other operand. Floor preserves order.
        "//" if p > 0 || q < 0 => corners(floor(l, p), floor(l, q), floor(h, p), floor(h, q)),
        "%" if p == q && p != 0 && l == h => {
            let r = l - p * floor(l, p);
            (r, r)
        }
        "%" if p > 0 => (0, q - 1),
        "%" if q < 0 => (p + 1, 0),
        _ => return TOP,
    };
    // Discard overflowing results, never use wrapping endpoints.
    let lo = lo.max(i128::from(i64::MIN));
    let hi = hi.min(i128::from(i64::MAX));
    if lo <= hi {
        (lo as i64, hi as i64)
    } else {
        TOP
    }
}

// Refine simple comparisons. Ignore unsupported tests and keep both paths
// even if one looks infeasible. Expressions cannot mutate the environment.
fn split(test: &Expr, yes: &mut Env<'_>, no: &mut Env<'_>) {
    if let Expr::Not(inner) = test {
        return split(inner, no, yes);
    }
    let Expr::Binary(op, x, y) = test else { return };
    let Expr::Var(name) = &**x else { return };
    let (p, q) = expr(y, yes);
    let (left, right) = match op.as_str() {
        "<" => ((i64::MIN, q.saturating_sub(1)), (p, i64::MAX)),
        "<=" => ((i64::MIN, q), (p.saturating_add(1), i64::MAX)),
        ">" => ((p.saturating_add(1), i64::MAX), (i64::MIN, q)),
        ">=" => ((p, i64::MAX), (i64::MIN, q.saturating_sub(1))),
        "==" => ((p, q), TOP),
        "!=" => (TOP, (p, q)),
        _ => return,
    };
    let intersect = |env: &mut Env<'_>, (lo, hi): Interval| {
        if let Some(value) = env.get_mut(name.as_str()) {
            let next = (value.0.max(lo), value.1.min(hi));
            if next.0 <= next.1 {
                *value = next;
            }
        }
    };
    intersect(yes, left);
    intersect(no, right);
}

fn expr(x: &Expr, env: &Env<'_>) -> Interval {
    let literal = |s: &str| s.parse::<i64>().map(|n| (n, n)).unwrap_or(TOP);
    match x {
        Expr::Int(s) => literal(s),
        Expr::Var(k) => env.get(k.as_str()).copied().unwrap_or(TOP),
        Expr::Neg(v) => match &**v {
            Expr::Int(s) => literal(&format!("-{s}")),
            _ => math("-", (0, 0), expr(v, env)),
        },
        Expr::Binary(op, a, b) => math(op, expr(a, env), expr(b, env)),
        Expr::If(test, a, b) => {
            let mut yes = env.clone();
            let mut no = env.clone();
            split(test, &mut yes, &mut no);
            hull(expr(a, &yes), expr(b, &no))
        }
        Expr::Not(_) => TOP,
    }
}

fn suite<'a>(body: &'a [Stmt], env: &mut Env<'a>) -> Option<()> {
    for statement in body {
        match statement {
            Stmt::Set(k, x) => {
                env.insert(k, expr(x, env));
            }
            Stmt::If(test, a, b) => {
                let mut other = env.clone();
                split(test, env, &mut other);
                suite(a, env)?;
                suite(b, &mut other)?;
                env.retain(|name, value| {
                    if let Some(rhs) = other.get(name) {
                        *value = hull(*value, *rhs);
                        true
                    } else {
                        false
                    }
                });
            }
            Stmt::Return(_) => return None,
        }
    }
    Some(())
}

fn image(rule: &Rule, fields: &[Interval]) -> Option<Vec<Interval>> {
    let (Stmt::Return(out), body) = rule.body.split_last()? else {
        return None;
    };
    if out.len() != fields.len() {
        return None;
    }
    let mut env: Env<'_> = rule
        .params
        .iter()
        .map(String::as_str)
        .zip(fields.iter().copied().chain(std::iter::once((0, 255))))
        .collect();
    if env.len() != rule.params.len() {
        return None;
    }
    suite(body, &mut env)?;
    // Return fields are evaluated against the same final snapshot.
    Some(out.iter().map(|x| expr(x, &env)).collect())
}

fn contains(outer: &[Interval], inner: &[Interval]) -> bool {
    outer.len() == inner.len()
        && outer
            .iter()
            .zip(inner)
            .all(|(&(lo, hi), &(l, h))| lo <= l && h <= hi)
}

/// Requires a validated step rule and the actual state entering the loop.
/// Only a box containing the seed and enclosing its own one-step image can
/// escape this function. Widening affects precision and cost, never validity.
pub fn infer(rule: &Rule, initial: &[i64]) -> Vec<(i64, i64)> {
    if rule.params.len() != initial.len() {
        return vec![TOP; rule.params.len()];
    }
    close(rule, initial)
}

/// Only for a validated byte loop with one final, read-only item input.
pub fn infer_bytes(rule: &Rule, initial: &[i64]) -> Vec<Interval> {
    if rule.params.len() != initial.len() + 1 {
        return vec![TOP; initial.len()];
    }
    close(rule, initial)
}

fn close(rule: &Rule, initial: &[i64]) -> Vec<Interval> {
    // The only extended arity allowed by our callers is the byte driver,
    // which appends one read-only input at the end of the state vector.
    let fallback = || vec![TOP; initial.len()];
    if !(1..=16).contains(&initial.len())
        || !(initial.len()..=initial.len() + 1).contains(&rule.params.len())
    {
        return fallback();
    }
    let seed: Vec<_> = initial.iter().map(|&x| (x, x)).collect();
    let mut bounds = seed.clone();
    for round in 0..8 {
        let Some(mut next) = image(rule, &bounds) else {
            return fallback();
        };
        for (x, &start) in next.iter_mut().zip(&seed) {
            *x = hull(*x, start);
        }
        if contains(&bounds, &next) {
            // Try one narrower candidate, e.g. after a guarded increment.
            // Explicitly recheck its closure without assuming monotonicity.
            if next != bounds {
                if let Some(check) = image(rule, &next) {
                    if contains(&next, &check) {
                        return next;
                    }
                }
            }
            return bounds;
        }
        for (current, candidate) in bounds.iter_mut().zip(next) {
            if round < 2 {
                *current = hull(*current, candidate);
            } else {
                if candidate.0 < current.0 {
                    current.0 = i64::MIN;
                }
                if candidate.1 > current.1 {
                    current.1 = i64::MAX;
                }
            }
        }
    }
    fallback()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::interpreter::Interpreter;
    use crate::reader::read_rules;

    fn make(names: &str, body: &str) -> Rule {
        let zeros = vec!["0"; names.split(',').count()].join(",");
        let text = format!(
            "def initial(seed):\n    return {zeros},\ndef step({names}):\n    {}\n",
            body.replace('\n', "\n    ")
        );
        read_rules(&text).unwrap().step
    }

    fn sample(rule: &Rule, start: &[i64]) -> Vec<Interval> {
        let bounds = infer(rule, start);
        assert!(contains(&bounds, &image(rule, &bounds).unwrap()));
        let mut vm = Interpreter::new(rule, start.len(), start.len()).unwrap();
        let mut point = start.to_vec();
        for _ in 0..256 {
            for (&x, &(lo, hi)) in point.iter().zip(&bounds) {
                assert!((lo..=hi).contains(&x));
            }
            point = vm.run(&point).unwrap();
        }
        bounds
    }

    #[test]
    fn stream_and_immutable_parameters() {
        let rule = make(
            "s,k,m,hits",
            "s = (s*k+19)%m\nif s%7 == 3:\n    hits += 1\nreturn s,k,m,hits",
        );
        let bounds = sample(&rule, &[93, 48271, 2147483647, 0]);
        assert_eq!(
            bounds,
            [
                (0, 2147483646),
                (48271, 48271),
                (2147483647, 2147483647),
                (0, i64::MAX)
            ]
        );
    }

    #[test]
    fn branches_temporaries_and_parallel_return() {
        let rule = make(
            "i,x,y",
            "if i < 30:\n    t = i+1\nelse:\n    t = 0\nreturn t, y, (x-3) % -13",
        );
        let bounds = sample(&rule, &[0, 0, -3]);
        assert_eq!(bounds, [(0, 30), (-12, 0), (-12, 0)]);
        let r = make("x", "return x-1 if x > -7 else 9,");
        assert_eq!(sample(&r, &[3]), [(-7, 9)]);
    }

    #[test]
    fn byte_bounds_are_separate_from_an_ordinary_rule() {
        let mut r = make("older,last,x", "return last,x,x,");
        if let Some(Stmt::Return(out)) = r.body.last_mut() {
            out.pop();
        }
        assert_eq!(infer_bytes(&r, &[0, 0]), [(0, 255), (0, 255)]);
        assert_eq!(infer(&r, &[0, 0]), [TOP; 3]);
        assert!(infer_bytes(&r, &[]).is_empty());
    }

    #[test]
    fn signed_edges_and_failing_step() {
        let (lo, hi) = TOP;
        assert_eq!(math("%", (lo, lo), (-1, -1)), (0, 0));
        assert_eq!(math("//", (lo, lo), (-1, -1)), TOP);
        assert_eq!(math("//", (-20, 13), (-4, -3)), (-5, 6));
        assert_eq!(math("*", (-4, 8), (-7, 3)), (-56, 28));
        assert_eq!(math("//", TOP, (-1, 2)), TOP);
        let rule = make("x", "return x+1,");
        let bounds = infer(&rule, &[hi - 3]);
        assert_eq!(bounds[0].1, hi);
        let mut vm = Interpreter::new(&rule, 1, 1).unwrap();
        assert!(vm.run(&[hi]).is_err());
        assert_eq!(infer(&rule, &[]), [TOP]);
    }
}
