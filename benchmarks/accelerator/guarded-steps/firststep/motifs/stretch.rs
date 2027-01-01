//! Consume a real prefix, prove a jump over complete copies, then process
//! every unclaimed byte. The scan has no access to an implicit input index.
use crate::{interpreter::Interpreter, proof, reader::Scan, repeat};

const LAST: usize = 96;
const MAX_WORK: usize = 2_000_000;

fn advance(engine: &mut Interpreter, mut state: Vec<i64>, input: &[u8]) -> Option<Vec<i64>> {
    for &x in input {
        state.push(i64::from(x));
        state = engine.run(&state).ok()?;
    }
    Some(state)
}

pub struct Jump {
    pub state: Vec<i64>,
    pub used: usize,
    pub skipped: usize,
    pub kind: i64,
}

pub fn attempt(scan: &Scan, input: &[u8], engine: &mut Interpreter) -> Option<Jump> {
    let (start, p, copies) = repeat::find(input)?;
    let block = &input[start..start + p];
    let budget = MAX_WORK.checked_div(engine.nodes.max(1))?.min(16_384);
    if start + p > budget {
        return None;
    }
    let initial = advance(engine, scan.initial.clone(), &input[..start])?;
    let mut past = vec![initial];
    let limit = LAST.min(copies / 2).min((budget - start) / p);
    for k in 1..=limit {
        let state = advance(engine, past.last()?.clone(), block)?;
        let remaining = copies - k;
        let used = start + k * p;
        // A repeated full state at a block boundary is already a proof.
        if let Some(i) = past.iter().rposition(|before| before == &state) {
            let width = k - i;
            let skipped = remaining / width * width * p;
            if skipped > 0 {
                return Some(Jump {
                    state,
                    used,
                    skipped,
                    kind: 60,
                });
            }
        }
        past.push(state);
        if k < 6 || (k % 6 != 0 && k != 7 && k != 8) {
            continue;
        }
        // At most six prior states are required for each attempt. A
        // wider motif also handles control cycles spanning several rows.
        let stride = k / 6;
        if stride * p > 2048 || (k > 8 && !matches!(stride, 2..=8 | 12 | 16)) {
            continue;
        }
        let samples: Vec<_> = (0..6).rev().map(|j| past[k - j * stride].clone()).collect();
        let blocks = remaining / stride;
        let motif = &input[used..used + stride * p];
        if let Some(result) = proof::bytes(&scan.step, &samples, motif, blocks) {
            return Some(Jump {
                state: result,
                used,
                skipped: blocks * stride * p,
                kind: 61,
            });
        }
    }
    None
}

pub fn tail(engine: &mut Interpreter, state: Vec<i64>, data: &[u8]) -> Option<Vec<i64>> {
    advance(engine, state, data)
}
