// Shared checked expression writer followed by this single-state driver.
// Only the current state can be advanced by the compiled code. Its entry
// bounds come from the initial state and a checked inductive enclosure.
type Entry = unsafe extern "C" fn(*mut i64, i64) -> i64;

fn successor(
    writer: &mut Emit<'_, '_>,
    rule: &Rule,
    fields: &[Value],
    bounds: &[(i64, i64)],
) -> Result<Vec<Num>> {
    let params: Env = rule
        .params
        .iter()
        .cloned()
        .zip(fields.iter().zip(bounds).map(|(&id, &(lo, hi))| {
            if lo == hi {
                writer.const64(lo)
            } else {
                Num { id, lo, hi }
            }
        }))
        .collect();
    let Some((Stmt::Return(xs), body)) = rule.body.split_last() else {
        return Err("missing output".into());
    };
    if xs.len() != fields.len() || params.len() != fields.len() || rule.params.len() != fields.len()
    {
        return Err("input width".into());
    }
    let env = writer.seq(body, params)?;
    xs.iter().map(|x| writer.expr(x, &env)).collect()
}

struct Kernel {
    module: Option<JITModule>,
    entry: Entry,
    state: [i64; 16],
    width: usize,
}

impl Drop for Kernel {
    fn drop(&mut self) {
        // SAFETY: this private owner is the only place that retains an
        // entry address. There is no callback and no active invocation.
        // Reclaim the finalized JIT memory as soon as calculation ends.
        if let Some(module) = self.module.take() {
            unsafe { module.free_memory() }
        }
    }
}

impl Kernel {
    fn advance(&mut self, ticks: usize) -> Result<()> {
        if ticks > 100_000_000 {
            return Err("too many steps".into());
        }
        // SAFETY: the finalized C entry uses one pointer and a signed
        // count. Its only memory accesses are aligned 8-byte fields 0..n,
        // n<=16. The buffer lives exclusively in this kernel. On an
        // arithmetic error no partial state is used.
        let error = unsafe { (self.entry)(self.state.as_mut_ptr(), ticks as i64) };
        if error != 0 {
            return Err("arithmetic overflow or zero divisor".into());
        }
        Ok(())
    }
}

fn compile(rule: &Rule, start: &[i64]) -> Result<Kernel> {
    let n = rule.params.len();
    if !(1..=16).contains(&n) || start.len() != n {
        return Err("state width".into());
    }
    let bounds = crate::invariants::infer(rule, start);
    let builder = JITBuilder::with_flags(&[("opt_level", "speed")], default_libcall_names())
        .map_err(|e| e.to_string())?;
    let mut module = JITModule::new(builder);
    let target = module.target_config();
    if target.pointer_type() != I64 {
        return Err("requires a 64-bit target".into());
    }
    let mut ctx = module.make_context();
    let mut sig = module.make_signature();
    for _ in 0..2 {
        sig.params.push(AbiParam::new(I64))
    }
    sig.returns.push(AbiParam::new(I64));
    let f = module
        .declare_function("advance", Linkage::Local, &sig)
        .map_err(|e| e.to_string())?;
    ctx.func.signature = sig;
    ctx.func.name = UserFuncName::user(0, f.as_u32());
    let mut fc = FunctionBuilderContext::new();
    {
        let mut b = FunctionBuilder::new(&mut ctx.func, &mut fc);
        let entry = b.create_block();
        let header = b.create_block();
        let body = b.create_block();
        let done = b.create_block();
        let error = b.create_block();
        b.append_block_params_for_function_params(entry);
        b.switch_to_block(entry);
        let ptr = b.block_params(entry)[0];
        let ticks = b.block_params(entry)[1];
        let left = b.append_block_param(header, I64);
        let fields: Vec<_> = (0..n).map(|_| b.append_block_param(header, I64)).collect();
        let mut args: Vec<BlockArg> = vec![ticks.into()];
        for i in 0..n {
            let value = b.ins().load(I64, MemFlagsData::new(), ptr, (8 * i) as i32);
            args.push(value.into());
        }
        b.ins().jump(header, &args);
        b.switch_to_block(header);
        b.ins().brif(left, body, &[], done, &[]);
        b.switch_to_block(body);
        let mut writer = Emit {
            b: &mut b,
            error,
            nodes: 0,
        };
        let next = successor(&mut writer, rule, &fields, &bounds)?;
        let count = writer.b.ins().iadd_imm_s(left, -1);
        args.clear();
        args.push(count.into());
        args.extend(next.into_iter().map(|x| BlockArg::from(x.id)));
        writer.b.ins().jump(header, &args);
        b.switch_to_block(done);
        for (i, x) in fields.into_iter().enumerate() {
            b.ins().store(MemFlagsData::new(), x, ptr, (8 * i) as i32);
        }
        let ok = b.ins().iconst(I64, 0);
        b.ins().return_(&[ok]);
        b.switch_to_block(error);
        let bad = b.ins().iconst(I64, 1);
        b.ins().return_(&[bad]);
        b.seal_all_blocks();
        b.finalize(target);
    }
    module
        .define_function(f, &mut ctx)
        .map_err(|e| e.to_string())?;
    module.finalize_definitions().map_err(|e| e.to_string())?;
    let ptr = module.get_finalized_function(f);
    // SAFETY: both signature and field layout were constructed above.
    let entry = unsafe { std::mem::transmute::<*const u8, Entry>(ptr) };
    let mut state = [0; 16];
    state[..n].copy_from_slice(start);
    Ok(Kernel {
        module: Some(module),
        entry,
        state,
        width: n,
    })
}

// All visits in a repeated cycle have the same control and the same
// autonomous counter increments at corresponding phases. The shift between
// consecutive copies is fixed, so an extremum over all complete future
// copies occurs in the observed or the final translated copy. Run the
// incomplete suffix normally, so no claim is needed about partial cycles.
fn shifted(
    anchor: &[i64; 16],
    current: &[i64; 16],
    low: &[i64; 16],
    high: &[i64; 16],
    slots: &[usize],
    times: usize,
) -> Option<[i64; 16]> {
    let mut next = *current;
    for &i in slots {
        let delta = (i128::from(current[i]) - i128::from(anchor[i])) * times as i128;
        i64::try_from(i128::from(low[i]) + delta).ok()?;
        i64::try_from(i128::from(high[i]) + delta).ok()?;
        next[i] = i64::try_from(i128::from(current[i]) + delta).ok()?;
    }
    Some(next)
}

pub fn resume(rule: &Rule, start: &[i64], ticks: usize, probe: bool) -> Result<(Vec<i64>, usize)> {
    if ticks > 100_000_000 {
        return Err("too many steps".into());
    }
    let mut machine = compile(rule, start)?;
    let mut left = ticks;
    let mut skipped = 0;
    if probe && ticks >= 200_000 {
        if let Some(mask) = crate::projected::mask(rule) {
            let slots: Vec<_> = (0..machine.width)
                .filter(|i| mask & (1 << i) != 0)
                .collect();
            let controls: Vec<_> = (0..machine.width)
                .filter(|i| mask & (1 << i) == 0)
                .collect();
            let mut anchor = machine.state;
            let mut low = [i64::MAX; 16];
            let mut high = [i64::MIN; 16];
            let mut span = 0;
            let mut limit = 4096;
            for _ in 0..(ticks / 8).min(65_536) {
                machine.advance(1)?;
                left -= 1;
                span += 1;
                for &i in &slots {
                    low[i] = low[i].min(machine.state[i]);
                    high[i] = high[i].max(machine.state[i]);
                }
                if controls.iter().all(|&i| machine.state[i] == anchor[i]) {
                    let repeats = left / span;
                    if let Some(next) =
                        shifted(&anchor, &machine.state, &low, &high, &slots, repeats)
                    {
                        // This is the exact state after successful ticks,
                        // so the loop-entry interval invariant still holds.
                        machine.state = next;
                        skipped = repeats * span;
                        left -= skipped;
                    }
                    break;
                }
                if span == limit {
                    anchor = machine.state;
                    low.fill(i64::MAX);
                    high.fill(i64::MIN);
                    span = 0;
                    limit *= 12;
                }
            }
        }
    }
    machine.advance(left)?;
    Ok((machine.state[..machine.width].to_vec(), skipped))
}
