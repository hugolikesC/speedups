//! Factor checked running totals out of a small finite-state byte scan.
//! No profile, learned transition or cached code crosses the request.
use crate::interpreter::Interpreter;
use crate::reader::{Expr, Scan, Stmt};
use std::collections::BTreeSet;
type Names = BTreeSet<String>;

// Detect an isolated running total. The old value must appear only as
// the left operand of its own addition or subtraction. Every branch
// must touch that field at most once during a single input byte.
fn reads(e: &Expr, k: &str) -> bool {
    match e {
        Expr::Var(name) => k == name,
        Expr::Int(_) => false,
        Expr::Neg(a) | Expr::Not(a) => reads(a, k),
        Expr::If(a, b, c) => reads(a, k) || reads(b, k) || reads(c, k),
        Expr::Binary(_, a, b) => reads(a, k) || reads(b, k),
    }
}

fn touches(body: &[Stmt], k: &str) -> Option<usize> {
    let mut count = 0;
    for stmt in body {
        count += match stmt {
            Stmt::Set(name, e) if name == k => {
                let Expr::Binary(op, a, b) = e else {
                    return None;
                };
                if !matches!(op.as_str(), "+" | "-")
                    || !matches!(a.as_ref(),Expr::Var(x) if x==k)
                    || reads(b, k)
                {
                    return None;
                }
                1
            }
            Stmt::Set(_, e) if !reads(e, k) => 0,
            Stmt::If(test, x, y) if !reads(test, k) => touches(x, k)?.max(touches(y, k)?),
            _ => return None,
        };
        if count > 1 {
            return None;
        }
    }
    Some(count)
}

fn changed(body: &[Stmt], names: &mut Names) {
    for stmt in body {
        match stmt {
            Stmt::Set(k, _) => {
                names.insert(k.clone());
            }
            Stmt::If(_, x, y) => {
                changed(x, names);
                changed(y, names);
            }
            Stmt::Return(_) => {}
        }
    }
}

// A field overwritten by the current input on every iteration can be
// coarsened when all reads of its old value are equality tests against
// integer literals. Preserve each compared value. Use one other value
// for the rest, then restore the actual last byte before the final code.
fn partition(e: &Expr, key: &str, keep: &mut BTreeSet<i64>) -> bool {
    match e {
        Expr::Int(_) => true,
        Expr::Var(k) => k != key,
        Expr::Neg(x) | Expr::Not(x) => partition(x, key, keep),
        Expr::If(x, y, z) => {
            partition(x, key, keep) && partition(y, key, keep) && partition(z, key, keep)
        }
        Expr::Binary(op, x, y) => {
            if matches!(op.as_str(), "==" | "!=") {
                let pair = (x.as_ref(), y.as_ref());
                if let (Expr::Var(k), Expr::Int(i)) | (Expr::Int(i), Expr::Var(k)) = pair {
                    if k == key {
                        if let Ok(v) = i.parse::<i64>() {
                            keep.insert(v);
                            return true;
                        }
                    }
                }
            }
            partition(x, key, keep) && partition(y, key, keep)
        }
    }
}
fn only_tests(body: &[Stmt], key: &str, keep: &mut BTreeSet<i64>) -> bool {
    body.iter().all(|s| match s {
        Stmt::Set(k, e) => k != key && partition(e, key, keep),
        Stmt::If(t, a, b) => {
            partition(t, key, keep) && only_tests(a, key, keep) && only_tests(b, key, keep)
        }
        Stmt::Return(_) => false,
    })
}
fn previous(scan: &Scan, body: &[Stmt]) -> Option<(usize, BTreeSet<i64>)> {
    let (Stmt::Set(key, Expr::Var(item)), rest) = body.split_last()? else {
        return None;
    };
    if scan.step.params.last()? != item {
        return None;
    }
    let slot = scan.step.params[..scan.initial.len()]
        .iter()
        .position(|name| name == key)?;
    let mut keep = BTreeSet::new();
    if !only_tests(rest, key, &mut keep) || keep.contains(&-1) {
        return None;
    }
    Some((slot, keep))
}

// A byte is neutral only if *every* row keeps its control state and all
// increments are zero. Such a column can be omitted without knowing which
// row will arrive at this point. No transition is inferred from a sample.
fn sparse(data: &[u8], next: &[u16], weights: &[i64], width: usize) -> Option<(usize, Vec<u32>)> {
    let mut keys = Vec::new();
    for x in 0..256 {
        if (x..next.len()).step_by(256).any(|i| {
            next[i] as usize != i - x || weights[i * width..(i + 1) * width].iter().any(|&v| v != 0)
        }) {
            if keys.len() == 4 {
                return None;
            }
            keys.push(x as u8);
        }
    }
    if keys.is_empty() {
        return Some((0, vec![0; next.len()]));
    }
    if keys.len() == 1 && next.len() == 256 {
        // This form permits an ordinary optimizing compiler to vectorize
        // the single equality count. The file limit is below u32::MAX.
        let needle = keys[0];
        let mut seen = vec![0; 256];
        seen[needle as usize] = data.iter().map(|&x| u32::from(x == needle)).sum();
        return Some((0, seen));
    }
    // A small prefix only chooses between two exact algorithms.
    if data.iter().take(1024).filter(|b| keys.contains(b)).count() > 256 {
        return None;
    }
    Some(match keys.as_slice() {
        &[a] => selected(data, next, [a]),
        &[a, b] => selected(data, next, [a, b]),
        &[a, b, c] => selected(data, next, [a, b, c]),
        &[a, b, c, d] => selected(data, next, [a, b, c, d]),
        _ => return None,
    })
}

fn selected<const K: usize>(data: &[u8], next: &[u16], keys: [u8; K]) -> (usize, Vec<u32>) {
    let mut groups = data.chunks_exact(8);
    let mut visits = vec![0u32; next.len()];
    let mut base = 0;
    let tests = keys.map(|key| u64::from_le_bytes([key; 8]));
    for group in &mut groups {
        let word = u64::from_le_bytes(group.try_into().unwrap());
        let mut hits = 0;
        for &key in &tests {
            let x = word ^ key;
            // A zero byte always borrows and sets its high bit, including
            // after an incoming borrow. An adjacent 1 may also be selected.
            // Such extra positions execute the ordinary transition. All
            // skipped bytes are guaranteed neutral, and order is preserved.
            hits |= x.wrapping_sub(0x0101_0101_0101_0101) & !x & 0x8080_8080_8080_8080;
        }
        while hits != 0 {
            let offset = hits.trailing_zeros() as usize / 8;
            let edge = base + group[offset] as usize;
            visits[edge] += 1;
            base = next[edge] as usize;
            hits &= hits - 1;
        }
    }
    for &x in groups.remainder() {
        let edge = base + x as usize;
        visits[edge] += 1;
        base = next[edge] as usize;
    }
    (base / 256, visits)
}

fn collect(data: &[u8], next: &[u16]) -> (usize, Vec<u32>) {
    if next.len() == 256 {
        // Multiple banks shorten the dependency chain on repeated bytes.
        let mut counts = [[0u32; 256]; 4];
        let mut groups = data.chunks_exact(4);
        for chunk in &mut groups {
            for i in 0..4 {
                counts[i][chunk[i] as usize] += 1;
            }
        }
        for &b in groups.remainder() {
            counts[0][b as usize] += 1;
        }
        for i in 0..256 {
            counts[0][i] += counts[1][i] + counts[2][i] + counts[3][i];
        }
        return (0, counts[0].to_vec());
    }
    let mut visits = vec![0u32; next.len()];
    // If every state has the same successor for each byte, the previous
    // byte alone identifies the current row. The loop has no recurrence.
    if let Some((&first, _)) = data.split_first() {
        let row = &next[..256];
        if next.chunks_exact(256).all(|part| part == row) {
            visits[first as usize] = 1;
            for pair in data.windows(2) {
                visits[row[pair[0] as usize] as usize + pair[1] as usize] += 1;
            }
            return (row[*data.last().unwrap() as usize] as usize / 256, visits);
        }
    }
    let mut base = 0;
    for &x in data {
        let edge = base + x as usize;
        visits[edge] += 1;
        base = next[edge] as usize;
    }
    (base / 256, visits)
}

pub fn try_run(scan: &Scan, data: &[u8], eval: &mut Interpreter) -> Option<(Vec<i64>, String)> {
    let (_, body) = scan.step.body.split_last()?;
    let n = scan.initial.len();
    let mut writes = Names::new();
    changed(body, &mut writes);
    let sums: Vec<_> = scan.step.params[..n]
        .iter()
        .enumerate()
        .filter(|(_, k)| writes.contains(k.as_str()) && touches(body, k) == Some(1))
        .map(|(i, _)| i)
        .collect();
    if sums.is_empty() {
        return None;
    }
    if data.len() > 100_000_000 {
        return None;
    }
    let prev = previous(scan, body);
    let canonical = |state: &mut [i64]| {
        if let Some((i, keep)) = &prev {
            if !keep.contains(&state[*i]) {
                state[*i] = -1;
            }
        }
    };
    let mut first = scan.initial.clone();
    canonical(&mut first);
    for &i in &sums {
        first[i] = 0;
    }
    let mut states = vec![first];
    let mut next = Vec::new();
    let mut weights = Vec::new();
    let mut low = vec![0i64; sums.len()];
    let mut high = vec![0i64; sums.len()];
    let mut row = 0;
    while row < states.len() {
        if (row + 1) * 256 * eval.nodes > 256_000 {
            return None;
        }
        let mut seed = states[row].clone();
        seed.push(0);
        for byte in 0..256 {
            seed[n] = byte;
            let mut state = eval.run(&seed).ok()?;
            canonical(&mut state);
            for (j, &i) in sums.iter().enumerate() {
                let value = state[i];
                weights.push(value);
                low[j] = low[j].min(value);
                high[j] = high[j].max(value);
                state[i] = 0;
            }
            let dest = if let Some(id) = states.iter().position(|v| v == &state) {
                id
            } else {
                if states.len() == 8 {
                    return None;
                }
                states.push(state);
                states.len() - 1
            };
            next.push((dest * 256) as u16);
        }
        row += 1;
    }
    // A delta may depend on the byte and on finite control, never on any
    // running total. Bounds include zero to cover every possible prefix.
    for (j, &i) in sums.iter().enumerate() {
        let initial = i128::from(scan.initial[i]);
        for &delta in &[low[j], high[j]] {
            i64::try_from(initial + i128::from(delta) * data.len() as i128).ok()?;
        }
    }
    let shortcut = sparse(data, &next, &weights, sums.len());
    let label = if shortcut.is_some() {
        "sparse"
    } else {
        "table"
    };
    let (end, hist) = shortcut.unwrap_or_else(|| collect(data, &next));
    let mut answer = states[end].clone();
    if let Some((i, _)) = prev {
        answer[i] = data.last().map_or(scan.initial[i], |&x| i64::from(x));
    }
    for (j, &i) in sums.iter().enumerate() {
        let mut value = i128::from(scan.initial[i]);
        for (k, &count) in hist.iter().enumerate() {
            value += i128::from(count) * i128::from(weights[k * sums.len() + j]);
        }
        answer[i] = i64::try_from(value).ok()?;
    }
    Some((answer, format!("{label}-{}", states.len())))
}

#[cfg(test)]
mod tests {
    use super::{collect, selected};

    // Cover adjacent borrow propagation, including long runs, each possible
    // byte pair, a partial final word and state-dependent transitions.
    fn compare<const N: usize>(data: &[u8], needles: [u8; N]) {
        let mut next = Vec::new();
        for state in 0..3 {
            for x in 0..256 {
                let dest = if needles.contains(&(x as u8)) {
                    (state * 2 + x + 1) % 3
                } else {
                    state
                };
                next.push((dest * 256) as u16);
            }
        }
        let (slow_end, slow) = collect(data, &next);
        let (fast_end, fast) = selected(data, &next, needles);
        assert_eq!(slow_end, fast_end);
        for i in 0..slow.len() {
            if needles.contains(&(i as u8)) {
                assert_eq!(slow[i], fast[i]);
            }
        }
    }

    #[test]
    fn checked_pairs() {
        let mut bytes = Vec::new();
        for a in 0u8..=255 {
            for b in 0u8..=255 {
                bytes.extend([a, b, a, b, a, b, a, b]);
            }
        }
        for i in 0..8 {
            let input = &bytes[i..];
            compare(input, [0]);
            compare(input, [1, 255]);
            compare(input, [0, 34, 44]);
            compare(input, [255, 253, 127, 1]);
        }
    }
}
