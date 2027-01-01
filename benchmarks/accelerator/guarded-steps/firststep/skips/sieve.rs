//! Delete only iterations proved to be identities for every incoming state.
//! Run after the usual arity, definite-assignment and type checks. None means
//! run the original input, including after a late change in byte density.
use crate::reader::{Expr, Scan, Stmt};

// The two bits mean "may be false" and "may be true". None means a
// potentially failing operation, not an arbitrary but safe truth value.
const NO: u8 = 1;
const YES: u8 = 2;
const EITHER: u8 = NO | YES;

struct Proof<'a> {
    fields: &'a [String],
    item: &'a str,
    byte: i64,
    fuel: usize,
}

impl Proof<'_> {
    // An input field is safe to read but its value is completely unknown.
    // Never substitute the initial state or inspect a mutable temporary.
    fn atom(&self, e: &Expr) -> Option<(i64, i64)> {
        let v = match e {
            Expr::Int(s) => s.parse().ok()?,
            Expr::Var(s) if s == self.item => self.byte,
            Expr::Var(s) if self.fields.contains(s) => return Some((i64::MIN, i64::MAX)),
            _ => return None,
        };
        Some((v, v))
    }

    fn test(&mut self, e: &Expr) -> Option<u8> {
        self.fuel = self.fuel.checked_sub(1)?;
        let answer = match e {
            Expr::Not(a) => match self.test(a)? {
                YES => NO,
                NO => YES,
                _ => EITHER,
            },
            Expr::Binary(op, a, b) if op == "and" || op == "or" => {
                let short = if op == "and" { NO } else { YES };
                let left = self.test(a)?;
                if left == short {
                    short
                } else {
                    (left & short) | self.test(b)?
                }
            }
            Expr::Binary(op, a, b) => {
                let (l, h) = self.atom(a)?;
                let (r, s) = self.atom(b)?;
                if l != h || r != s {
                    if !matches!(op.as_str(), "==" | "!=" | "<" | "<=" | ">" | ">=") {
                        return None;
                    }
                    EITHER
                } else {
                    let yes = match op.as_str() {
                        "==" => l == r,
                        "!=" => l != r,
                        "<" => l < r,
                        "<=" => l <= r,
                        ">" => l > r,
                        ">=" => l >= r,
                        _ => return None,
                    };
                    if yes {
                        YES
                    } else {
                        NO
                    }
                }
            }
            _ => match self.atom(e)? {
                (0, 0) => NO,
                (a, b) if a == b => YES,
                _ => EITHER,
            },
        };
        Some(answer)
    }

    fn idle(&mut self, body: &[Stmt]) -> bool {
        for stmt in body {
            let Stmt::If(test, yes, no) = stmt else {
                return false;
            };
            let Some(t) = self.test(test) else {
                return false;
            };
            if t & YES != 0 && !self.idle(yes) || t & NO != 0 && !self.idle(no) {
                return false;
            }
        }
        true
    }
}

const TOP: u64 = 0x8080_8080_8080_8080;
const LOW: u64 = !TOP;

fn repeat(x: u8) -> u64 {
    u64::from(x) * 0x0101_0101_0101_0101
}

// Exact lane mask, including adjacent zero and one bytes. Each 7-bit
// addition is <= 254, so no lane can affect its neighbour.
fn zeroes(x: u64) -> u64 {
    !(((x & LOW) + LOW) | x) & TOP
}

fn words(
    data: &[u8],
    keep: &[bool; 256],
    mut out: Vec<u8>,
    cap: usize,
    mask: impl Fn(u64) -> u64,
) -> Option<Vec<u8>> {
    let (chunks, tail) = data.as_chunks::<8>();
    for bytes in chunks {
        let mut hits = mask(u64::from_le_bytes(*bytes));
        while hits != 0 {
            if out.len() == cap {
                return None;
            }
            out.push(bytes[(hits.trailing_zeros() / 8) as usize]);
            hits &= hits - 1;
        }
    }
    append(tail, keep, out, cap)
}

fn append(data: &[u8], keep: &[bool; 256], mut out: Vec<u8>, cap: usize) -> Option<Vec<u8>> {
    for &b in data {
        if keep[b as usize] {
            if out.len() == cap {
                return None;
            }
            out.push(b);
        }
    }
    Some(out)
}

fn filter(data: &[u8], keep: &[bool; 256]) -> Option<Vec<u8>> {
    let keys: Vec<u8> = (0..=255).filter(|&b| keep[b as usize]).collect();
    let Some(&first) = keys.first() else {
        return Some(Vec::new());
    };
    if keys.len() == 256 {
        return None;
    }
    // The sample can only decline an optimization. Enforce the real limit
    // on every push, so density shifts cannot truncate an answer.
    let hits = data
        .chunks(data.len().div_ceil(8).max(1))
        .flat_map(|s| s.iter().take(16))
        .filter(|&&b| keep[b as usize])
        .count();
    if hits > 24 {
        return None;
    }
    let cap = (data.len() / 8).min(8 << 20);
    let mut out = Vec::new();
    out.try_reserve_exact(cap).ok()?;
    let last = keys[keys.len() - 1];
    let varying = keys.iter().fold(0u8, |a, &x| a | (x ^ first));
    // If every combination of the varying bits occurs, one masked equality
    // suffices. This includes any singleton and many pairs of punctuation.
    if 1usize << varying.count_ones() == keys.len() {
        let (key, fixed) = (repeat(first), repeat(!varying));
        return words(data, keep, out, cap, |x| zeroes((x ^ key) & fixed));
    }
    if usize::from(last - first) + 1 == keys.len() {
        // Compare the low seven bits against both endpoints. The additions
        // are <= 255 per lane. Account separately for crossing 127 -> 128.
        let a = repeat(128 - (first & 127));
        let b = repeat(127 - (last & 127));
        let half = repeat(first & 128);
        return words(data, keep, out, cap, |x| {
            let ge = (x & LOW) + a;
            let le = !((x & LOW) + b);
            if (first ^ last) & 128 == 0 {
                ge & le & !(x ^ half) & TOP
            } else {
                (ge & !x | le & x) & TOP
            }
        });
    }
    let eq = |x: u64, k: usize| zeroes(x ^ repeat(keys[k]));
    match keys.len() {
        2 => words(data, keep, out, cap, |x| eq(x, 0) | eq(x, 1)),
        3 => words(data, keep, out, cap, |x| eq(x, 0) | eq(x, 1) | eq(x, 2)),
        4 => words(data, keep, out, cap, |x| {
            eq(x, 0) | eq(x, 1) | eq(x, 2) | eq(x, 3)
        }),
        _ => append(data, keep, out, cap),
    }
}

pub fn select(scan: &Scan, data: &[u8]) -> Option<Vec<u8>> {
    if data.len() < 4096 {
        return None;
    }
    let (item, fields) = scan.step.params.split_last()?;
    let (Stmt::Return(out), body) = scan.step.body.split_last()? else {
        return None;
    };
    if fields.len() != scan.initial.len()
        || fields.contains(item)
        || out.len() != fields.len()
        || !out
            .iter()
            .zip(fields)
            .all(|(e, k)| matches!(e, Expr::Var(v) if v==k))
        || !body.iter().all(|s| matches!(s, Stmt::If(..)))
    {
        return None;
    }
    let mut proof = Proof {
        fields,
        item,
        byte: 0,
        fuel: 16384,
    };
    let mut keep = [false; 256];
    for (x, slot) in keep.iter_mut().enumerate() {
        proof.byte = x as i64;
        *slot = !proof.idle(body);
        if proof.fuel == 0 {
            return None;
        }
    }
    filter(data, &keep)
}
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn preserve_order_for_every_byte_and_tail() {
        let mut sets = vec![
            vec![0],
            vec![40, 41],
            vec![17, 235],
            vec![0, 128, 255],
            vec![2, 7, 233, 255],
            vec![0, 5, 6, 7, 120],
        ];
        for (a, b) in [
            (0, 18),
            (48, 57),
            (99, 131),
            (127, 128),
            (192, 255),
            (147, 233),
            (0, 254),
        ] {
            sets.push((a..=b).collect());
        }
        for set in sets {
            let keep = std::array::from_fn(|x| set.contains(&(x as u8)));
            let filler = keep.iter().position(|&k| !k).unwrap() as u8;
            for tail in 0..8 {
                let mut data = vec![filler; 4096 + tail];
                data.extend((0..256).map(|x| (73 * x + 1) as u8));
                let expected: Vec<_> = data.iter().copied().filter(|&x| keep[x as usize]).collect();
                assert_eq!(filter(&data, &keep), Some(expected));
            }
        }
    }

    #[test]
    fn abandon_if_late_hits_exceed_limit() {
        let mut data = vec![0; 8192];
        data[7000..].fill(1);
        let mut keep = [false; 256];
        keep[1] = true;
        assert_eq!(filter(&data, &keep), None);
    }

    #[test]
    fn only_skip_provably_unevaluated_errors() {
        let fields = ["state".to_owned()];
        let mut p = Proof {
            fields: &fields,
            item: "x",
            byte: 0,
            fuel: 100,
        };
        let var = |s: &str| Box::new(Expr::Var(s.into()));
        let danger = || Box::new(Expr::Binary("//".into(), var("state"), var("x")));
        let and = |a, b| Expr::Binary("and".into(), a, b);
        assert_eq!(p.test(&and(var("x"), danger())), Some(NO));
        assert_eq!(p.test(&and(danger(), var("x"))), None);
        assert_eq!(p.test(&and(var("state"), var("x"))), Some(NO));
        assert_eq!(p.test(&and(var("temporary"), var("x"))), None);
        p.byte = 1;
        assert_eq!(p.test(&and(var("state"), var("x"))), Some(EITHER));
    }
}
