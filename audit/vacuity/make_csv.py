import csv
rows = [
# project, theorem, module, check_a, check_b, check_c, verdict, evidence, lean_check_file
("HDLean","HDLean.Counter.Challenge.correctness","Designs.Counter.Challenge","witness","non-trivial","independent","meaningful",
 "Designs/Counter/Challenge.lean:8. Reset trace meets both RefinesAfterReset premises (HDLean/Semantics/Machine.lean:67); theorem applied to it; trivial/rfl/simp fail; spec is mod-10 counter (Designs/Counter/Spec.lean:4), impl is RTL design.","audit/vacuity/lean/HDLean/Check.lean"),
("HDLean","HDLean.Fifo.Challenge.correctness","Designs.Fifo.Challenge","witness","non-trivial","independent","meaningful",
 "Designs/Fifo/Challenge.lean:9. w=8 meets 0<w; resetSchedule meets reset premises; theorem instantiated. Spec is a bounded List queue (Designs/Fifo/Spec.lean:19), distinct outputs checked by decide.","audit/vacuity/lean/HDLean/Check.lean"),
("lambda-hdl","LambdaHDL.DesignOpt.runDesign_opt_eq","LambdaHDL.Proofs.DesignOpt","n/a","non-trivial","independent","meaningful",
 "LambdaHDL/Proofs/DesignOpt.lean:187, no hypotheses. HDesign.opt is not the identity (mux/and rewrites shown in Lean), so it relates two different designs; trivial/rfl/simp fail.","audit/vacuity/lean/lambda-hdl/Check.lean"),
("lambda-hdl","LambdaHDL.DCE.stepModule_dce_eq","LambdaHDL.Core.DCE","witness","non-trivial","independent","meaningful",
 "LambdaHDL/Core/DCE.lean:317. Only hypothesis TopSorted m.wires (DCE.lean:188) holds for a nonempty wire list (Lean example). Conclusion compares dceModule m with m.","audit/vacuity/lean/lambda-hdl/Check.lean"),
("ruby-lean","Ruby.Sorter.bitonicSorter_sorts","Ruby.Sorter.Correctness","witness","non-trivial","independent","meaningful",
 "Ruby/Sorter/Correctness.lean:57. k=1, n=2 meet 0<k; input decodes to [3,2,1,0], not sorted (decide), so output must permute. Spec is List.mergeSort of decoded words.","audit/vacuity/lean/ruby-lean/Check.lean"),
("ruby-lean","Ruby.Sorter.bitonicSorter_pipelined","Ruby.Sorter.Correctness","by-reading","non-trivial","independent","meaningful",
 "Correctness.lean:107. Same single hypothesis 0<k as bitonicSorter_sorts (witnessed); stream input type inhabited; conclusion is mergeSort of words sampled at t.","audit/vacuity/lean/ruby-lean/Check.lean"),
("wavelet","Wavelet.Compile.sim_compile_fn","Wavelet.Thm.Compile.Fn.Simulation","witness","non-trivial","independent","meaningful",
 "Wavelet/Thm/Compile/Fn/Simulation.lean:101. Identity Fn with concrete Arity/InterpConsts instances satisfies AffineVar; theorem instantiated; simp/trivial fail. Forward simulation (Semantics/Lts.lean:393) only.","audit/vacuity/lean/wavelet/Check.lean"),
("wavelet","Wavelet.compile_forward_sim","Wavelet.Thm.HighLevel","by-reading","non-trivial","independent","meaningful",
 "Wavelet/Thm/HighLevel.lean:71. Hypotheses AffineVar/AffineInrOp are syntactic and met by the Fn witness pattern; statement printed. Only source-to-dataflow direction; converse needs compile_strong_norm (HighLevel.lean:134), not checked.","audit/vacuity/lean/wavelet/Check.lean"),
("graphiti","Graphiti.JoinComm.refines / verified_rewrite","Graphiti.Core.Dataflow.Rewrites.JoinCommCorrect","witness","non-trivial","independent","meaningful",
 "JoinCommCorrect.lean:162,164. Built a concrete Environment instance (one join on Nat x Bool) so the typeclass hypothesis holds; refines instantiated; rhs has an initial state; phi (line 124) is not False.","audit/vacuity/lean/graphiti/Check.lean"),
("graphiti","Graphiti.LoopRewrite.refines","Graphiti.Core.Dataflow.Rewrites.LoopImplementationProof","by-reading","non-trivial","partial","meaningful",
 "LoopImplementationProof.lean:1197. Environment hypothesis not witnessed (same shape as JoinComm). Init states related (default_lhs_eq, phi_empty). Verified rhs uses a ghost tagger (LoopRewriteCorrect.lean:232-235), not executable LoopRewrite.rewrite.","audit/vacuity/lean/graphiti/Check.lean"),
("graphiti","Graphiti.run'_refines","Graphiti.Core.RewriterLemmas","by-reading","non-trivial","independent","meaningful",
 "RewriterLemmas.lean:345. Generic: needs a VerifiedRewrite (one exists for JoinComm with the witnessed environment) and a successful match/run; conclusion is module refinement of rewritten vs original graph.","audit/vacuity/lean/graphiti/Check.lean"),
("lean-mlir","denote_rewritePeepholeAt","LeanMLIR.Transforms.Rewrite.Rewrite","n/a","non-trivial","independent","meaningful",
 "LeanMLIR/LeanMLIR/Transforms/Rewrite/Rewrite.lean:167. No hypotheses; PeepholeRewrite carries lhs.denote = rhs.denote (line 138). If no match, rewrite is identity (rfl branch).","audit/vacuity/lean/lean-mlir/Check.lean"),
("lean-mlir","AlivePaperExamples.shift_mul; bitvec_AddSub_1309","SSA.Projects.InstCombine.PaperExamples","n/a","non-trivial","independent","meaningful",
 "PaperExamples.lean:18,59. Only parameter w. LHS is not always poison (w=8: (1<<2)*3 = 12, (5&3)+(5|3) = 8 by decide); refinement rejects distinct values and a wrong RHS.","audit/vacuity/lean/lean-mlir/Check.lean"),
("LNSym","SHA512.sha512_block_armv8_loop_1","Proofs.SHA512.SHA512Loop","by-reading","non-trivial","independent","meaningful",
 "Proofs/SHA512/SHA512Loop.lean:53. Prelude (SHA512Prelude.lean:71) fixes distinct state parts; its region separation is met concretely (Lean). Full ArmState witness not built (private fields). Postcondition narrow: N=1, 8 steps.","audit/vacuity/lean/LNSym/Check.lean"),
("LNSym","GCMGmultV8Program.gcm_gmult_v8_program_run_27","Proofs.AES-GCM.GCMGmultV8Sym","by-reading","non-trivial","independent","meaningful",
 "GCMGmultV8Sym.lean:187. Hypotheses fix program/PC/err/SP and memory reads; separation and H1_lo constraint met concretely. Conclusion against GCMV8.GCMGmultV8_alt. Proof reaches sorryAx (printed).","audit/vacuity/lean/LNSym/Check.lean"),
("sparkle","delay8.ved_u1 (#ved_u1, U1Stmt)","SparkleProof.Single / Tools.VedU1Contract","witness","non-trivial","independent","meaningful",
 "README.md:104-113; U1Stmt at Tools/VedU1Contract.lean:496. Re-ran #ved_u1 delay8 (kernel, no sorry). OrderStmt conjunct gives an arrangement, so OutputsStmt (for-all arrangements) is not vacuous: OutputsOn derived in Lean.","audit/vacuity/lean/sparkle/Check.lean"),
("sparkle","Sparkle.Verification.CounterProps.counter_counts_correctly","Sparkle.Verification.CounterProps","witness","non-trivial","independent","meaningful",
 "CounterProps.lean:76. n<256 met (n=7); trivial/rfl/simp fail (needs induction). Spec BitVec.ofNat 8 n is independent of nextState. Single-cycle siblings (lines 50-62) close by simp [nextState].","audit/vacuity/lean/sparkle/Check.lean"),
("sparkle","counter8_en.Verify.auto_assert_0","Sparkle.Verification.CounterProps","n/a","non-trivial","independent","meaningful",
 "Generated by Tools/SVParser/Macro.lean:92 with `by sorry`. Statement is true: proved without sorry in the check (reset implies next count 0). Project proof still sorry.","audit/vacuity/lean/sparkle/Check.lean"),
("systolic-abft-checker","Abft.single_error_located","AbftChecker","witness","non-trivial","independent","meaningful",
 "lean/AbftChecker.lean:185. A=B=ones, C=4s, d=1 at (2,1), m=2^18 meet all hypotheses at once; theorem applied. Spec IsCorrect via exact product (line 123). Model not linked to RTL (by design).","audit/vacuity/lean/systolic-abft-checker/Check.lean"),
("systolic-abft-checker","Abft.no_false_alarm_col / no_false_alarm_row","AbftChecker","witness","non-trivial","independent","meaningful",
 "AbftChecker.lean:138,143. IsCorrect m18 ones ones (fun _ _ => 4) holds; conclusion equates checksums computed two different ways (outCol vs refCol).","audit/vacuity/lean/systolic-abft-checker/Check.lean"),
("LeanHardware","CaseCPU.Bridge.rtl_isa_refinement","SourceRefinement (case_cpu/bridge)","witness","non-trivial","partial","meaningful",
 "case_cpu/bridge/SourceRefinement.lean:62. Only hypothesis reset=true (met). Reference (case_cpu/lean/Refinement.lean:101-106) replays instructions the pipeline itself retires: a pipeline that drops instructions would also satisfy it.","audit/vacuity/lean/LeanHardware/Check.lean"),
("LeanHardware","CaseCPU.Bridge.rtl_cycle_refinement","SourceRefinement (case_cpu/bridge)","witness","non-trivial","independent","meaningful",
 "SourceRefinement.lean:52. reset=true met; RTL projected state equals frozen cycle spec run. Depends on native_decide/bv_decide axioms (printed).","audit/vacuity/lean/LeanHardware/Check.lean"),
("LeanHardware","CaseCPU.drained_refinement","Refinement (case_cpu/lean)","witness","non-trivial","independent","meaningful",
 "case_cpu/lean/Refinement.lean:208. Non-degenerate witness: one addi then 8 idle cycles, no reset, pipeline drains, one instruction accepted (all by decide). Closes the dropped-instruction gap at the cycle-spec level.","audit/vacuity/lean/LeanHardware/Check.lean"),
("kaufmann_saccomani","Amulet.is_multiplier (examples/sp_ar_cl_4)","examples/sp_ar_cl_4.lean","n/a","non-trivial","independent","meaningful",
 "examples/sp_ar_cl_4.lean:244, no hypotheses. Circuit parsed from file bytes is not the default fallback (PacSat/Aiger.lean:184): 4+4 inputs, 8 outputs; A=3,B=5 gives 15 by decide. Operand layout aBits/bBits is user-supplied (line 29-31).","audit/vacuity/lean/kaufmann_saccomani/Check.lean; audit/vacuity/lean/kaufmann_saccomani/CheckEval.lean"),
]
with open('$ROOT/audit/vacuity/vacuity.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(["project","theorem","module","check_a","check_b","check_c","verdict","evidence","lean_check_file"])
    for r in rows:
        assert len(r)==9, r
        assert len(r[7].split())<=40, (r[1], len(r[7].split()))
        w.writerow(r)
print(len(rows))
