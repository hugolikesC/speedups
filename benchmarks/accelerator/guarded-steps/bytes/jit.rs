// Part of the same module as the recorded arithmetic emitter. Only this
// driver can form an address. Expressions in the input have no memory ops.
type ByteEntry = unsafe extern "C" fn(*mut i64, *const u8, i64) -> i64;

pub fn native(scan: &crate::reader::Scan, data: &[u8]) -> Result<Vec<i64>> {
    let n = scan.initial.len();
    if !(1..=16).contains(&n) || scan.step.params.len() != n + 1 || data.len() > 100_000_000 {
        return Err("invalid scan dimensions".into());
    }
    let builder = JITBuilder::with_flags(&[("opt_level", "speed")], default_libcall_names())
        .map_err(|e| e.to_string())?;
    let mut module = JITModule::new(builder);
    let target = module.target_config();
    if target.pointer_type() != I64 {
        return Err("native byte scans need 64-bit pointers".into());
    }
    let mut ctx = module.make_context();
    let mut sig = module.make_signature();
    for _ in 0..3 {
        sig.params.push(AbiParam::new(I64));
    }
    sig.returns.push(AbiParam::new(I64));
    let f = module
        .declare_function("scan", Linkage::Local, &sig)
        .map_err(|e| e.to_string())?;
    ctx.func.signature = sig;
    ctx.func.name = UserFuncName::user(0, f.as_u32());
    let mut fc = FunctionBuilderContext::new();
    {
        let mut b = FunctionBuilder::new(&mut ctx.func, &mut fc);
        let start = b.create_block();
        let test = b.create_block();
        let body = b.create_block();
        let done = b.create_block();
        let error = b.create_block();
        b.append_block_params_for_function_params(start);
        b.switch_to_block(start);
        let dst = b.block_params(start)[0];
        let base = b.block_params(start)[1];
        let len = b.block_params(start)[2];
        let idx = b.append_block_param(test, I64);
        let fields: Vec<_> = (0..n).map(|_| b.append_block_param(test, I64)).collect();
        let mut args: Vec<BlockArg> = vec![b.ins().iconst(I64, 0).into()];
        args.extend(
            scan.initial
                .iter()
                .map(|&x| BlockArg::from(b.ins().iconst(I64, x))),
        );
        b.ins().jump(test, &args);
        b.switch_to_block(test);
        let more = b.ins().icmp(IntCC::UnsignedLessThan, idx, len);
        b.ins().brif(more, body, &[], done, &[]);
        b.switch_to_block(body);
        // The only read is dominated by idx < len. Neither value can be
        // written by the caller's expressions or a branch in the rule.
        let addr = b.ins().iadd(base, idx);
        let byte = b.ins().load(I8, MemFlagsData::new(), addr, 0);
        let value = b.ins().uextend(I64, byte);
        let mut writer = Emit {
            b: &mut b,
            error,
            nodes: 0,
        };
        let mut env: Env = scan
            .step
            .params
            .iter()
            .cloned()
            .zip(fields.iter().copied().map(Num::unknown))
            .collect();
        env.insert(
            scan.step.params[n].clone(),
            Num {
                id: value,
                lo: 0,
                hi: 255,
            },
        );
        let Some((Stmt::Return(out), stmts)) = scan.step.body.split_last() else {
            return Err("expected final state".into());
        };
        if out.len() != n || env.len() != n + 1 {
            return Err("invalid state width".into());
        }
        let env = writer.seq(stmts, env)?;
        let mut next: Vec<BlockArg> = vec![writer.b.ins().iadd_imm_s(idx, 1).into()];
        for x in out {
            next.push(writer.expr(x, &env)?.id.into());
        }
        b.ins().jump(test, &next);
        b.switch_to_block(done);
        for (j, value) in fields.into_iter().enumerate() {
            b.ins()
                .store(MemFlagsData::new(), value, dst, (8 * j) as i32);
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
    let mut out = [0i64; 16];
    // SAFETY: this fixed signature uses the platform C ABI and 64-bit
    // pointers. The mutable output has n slots at fixed offsets, n <= 16.
    // The immutable byte slice lives through this call. Reads are one byte
    // at a time, behind the length check. The function pointer never escapes.
    let status = unsafe {
        let fun = std::mem::transmute::<*const u8, ByteEntry>(ptr);
        let rc = fun(out.as_mut_ptr(), data.as_ptr(), data.len() as i64);
        module.free_memory();
        rc
    };
    if status != 0 {
        return Err("integer overflow or zero divisor".into());
    }
    Ok(out[..n].to_vec())
}
