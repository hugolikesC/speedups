//! Prove one exact input region at a time. Only the value reached by the
//! previous region may seed the next one. Abandoning a speculative prefix
//! is safe because these checked rules have no visible effects.
use crate::{interpreter::Interpreter, pieces, proof, reader::Scan};

pub struct Progress {
    pub state: Vec<i64>,
    pub seen: usize,
    pub skipped: usize,
    pub jumps: usize,
}

pub fn advance(vm: &mut Interpreter, mut state: Vec<i64>, bytes: &[u8]) -> Option<Vec<i64>> {
    for &x in bytes {
        state.push(i64::from(x));
        state = vm.run(&state).ok()?;
    }
    Some(state)
}

// Predict the last six states from three using a quadratic interpolant.
// No extrapolation ever licenses a jump. Only the last value is assumed
// by the verifier, and that one is the actual interpreter state.
fn proposal(past: &[Vec<i64>], stride: usize, short: bool) -> Option<Vec<Vec<i64>>> {
    let k = past.len().checked_sub(1)?;
    if !short {
        return (0..6usize)
            .rev()
            .map(|j| past.get(k.checked_sub(j.checked_mul(stride)?)?).cloned())
            .collect();
    }
    let mut samples = vec![Vec::with_capacity(past[k].len()); 6];
    let b = past.get(k.checked_sub(stride)?)?;
    let a = past.get(k.checked_sub(2 * stride)?)?;
    for (i, &last) in past[k].iter().enumerate() {
        let now = last as i128;
        let d = now - b[i] as i128;
        let acc = d - b[i] as i128 + a[i] as i128;
        for (t, row) in (0..=5i128).rev().zip(&mut samples) {
            row.push(i64::try_from(now - t * d + (t * (t - 1) / 2) * acc).ok()?);
        }
    }
    Some(samples)
}

fn one(
    scan: &Scan,
    vm: &mut Interpreter,
    start: &[i64],
    block: &[u8],
    copies: usize,
    budget: usize,
) -> Option<(Vec<i64>, usize, usize)> {
    let p = block.len();
    let mut past = vec![start.to_vec()];
    let limit = (copies / 2).min(96).min(budget / p);
    for k in 1..=limit {
        let state = advance(vm, past.last()?.clone(), block)?;
        let left = copies - k;
        if let Some(i) = past.iter().rposition(|earlier| earlier == &state) {
            let d = k - i;
            return Some((state, k * p, left / d * d * p));
        }
        past.push(state);
        // First try a short quadratic fit. Then try the original degree
        // four fit and longer periods, still checking the entire domain.
        let short = k == 3 || k == 4;
        if !short && (k < 6 || (k % 6 != 0 && k != 7 && k != 8)) {
            continue;
        }
        let stride = if short { 1 } else { k / 6 };
        if stride * p > 2048 || (k > 8 && !matches!(stride, 2..=8 | 12 | 16)) {
            continue;
        }
        let Some(rows) = proposal(&past, stride, short) else {
            continue;
        };
        let count = left / stride;
        let repeated;
        let motif = if stride == 1 {
            block
        } else {
            repeated = block.repeat(stride);
            &repeated
        };
        if let Some(answer) = proof::bytes(&scan.step, &rows, motif, count) {
            return Some((answer, k * p, count * stride * p));
        }
    }
    None
}

pub fn attempt(scan: &Scan, data: &[u8], vm: &mut Interpreter) -> Option<Progress> {
    if data.len() < 65_536 {
        return None;
    }
    let regions = pieces::find(data);
    if regions.is_empty() {
        return None;
    }
    let budget = (2_000_000 / vm.nodes.max(1)).min(24_576);
    let mut prog = Progress {
        state: scan.initial.clone(),
        seen: 0,
        skipped: 0,
        jumps: 0,
    };
    for (start, period, copies) in regions {
        let pos = prog.seen + prog.skipped;
        let gap = start.checked_sub(pos)?;
        if gap > budget - prog.seen || gap > 8192 {
            break;
        }
        let input = advance(vm, prog.state.clone(), &data[pos..start])?;
        let block = &data[start..start + period];
        let Some((result, used, skipped)) =
            one(scan, vm, &input, block, copies, budget - prog.seen - gap)
        else {
            break;
        };
        prog.state = result;
        prog.seen += gap + used;
        prog.skipped += skipped;
        prog.jumps += 1;
    }
    (prog.skipped > 0).then_some(prog)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn speculative_history_is_integral_and_anchored() {
        let past = vec![vec![0, -4], vec![1, -2], vec![4, 0], vec![9, 2]];
        let seq = proposal(&past, 1, true).unwrap();
        assert_eq!(
            seq,
            vec![
                vec![4, -8],
                vec![1, -6],
                vec![0, -4],
                vec![1, -2],
                vec![4, 0],
                vec![9, 2]
            ]
        );
        assert!(proposal(&past, 1, false).is_none());
        assert!(proposal(&[vec![i64::MIN], vec![0], vec![i64::MAX]], 1, true).is_none());
    }
}
