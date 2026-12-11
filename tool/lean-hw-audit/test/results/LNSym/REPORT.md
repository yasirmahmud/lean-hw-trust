# Lean hardware trust audit

2907 theorems in 150 built modules; 112.6s; exit 1.
Counts: 2696 kernel, 196 bv_decide, 1 native_decide, 0 custom_axiom, 0 kernel_skipped, 14 sorry.
Cross-checks: 162; mismatches: 0. Generated lemmas excluded: 1135.

Non-kernel findings (all affected modules; theorem details in theorems.tsv):

- **bv_decide**: Arm.Insts.Common (11); Arm.Insts.DPSFP.Advanced_simd_copy (1); Arm.Memory.MemoryProofs (17); Arm.Memory.SeparateProofs (17); Proofs.AES-GCM.GCMGmultV8Sym (2); Proofs.AES-GCM.GCMInitV8Pre (2); Proofs.AES-GCM.GCMInitV8Sym (1); Proofs.Experiments.Abs.Abs (1); Proofs.Experiments.Abs.AbsVCG (1); Proofs.Experiments.Abs.AbsVCGTandem (1); Proofs.Experiments.AddLoop.AddLoop (3); Proofs.Experiments.AddLoop.AddLoopTandem (1); Proofs.Experiments.Max.MaxTandem (6); Proofs.Experiments.VCGen.AddLoopVCGen (5); Proofs.Experiments.VCGen.Popcount32VCGen (4); Proofs.Experiments.VCGen.SHA512Groups (6); Proofs.Experiments.VCGen.SHA512Groups0 (10); Proofs.Experiments.VCGen.SHA512Groups1 (10); Proofs.Experiments.VCGen.SHA512Groups2 (10); Proofs.Experiments.VCGen.SHA512Groups3 (10); Proofs.Experiments.VCGen.SHA512Rounds (4); Proofs.Experiments.VCGen.SHA512VCGen (25); Proofs.Popcount32 (1); Proofs.SHA512.SHA512LoopBlocks (42); Proofs.SHA512.SHA512_block_armv8_rules (5)
- **native_decide**: Tactics.PruneUpdatesLogic (1)
- **sorry**: Proofs.AES-GCM.AESGCMEncKernelSym (1); Proofs.AES-GCM.GCMGmultV8Sym (3); Proofs.Experiments.AddLoop.AddLoop (1); Proofs.Experiments.Memcpy.MemCpyVCG (1); Proofs.Experiments.MemoryAliasing (5); Proofs.SHA512.SHA512BlockSym (1); Proofs.SHA512.SHA512Loop (1); Proofs.SHA512.SHA512Prelude (1)
- Native code check: 34 auxiliary/use records resolved; reached []; modules: Proofs.Experiments.Abs.AbsVCG, Proofs.Experiments.Abs.AbsVCGTandem, Proofs.Experiments.AddLoop.AddLoop, Proofs.Experiments.AddLoop.AddLoopTandem, Proofs.Experiments.Max.MaxTandem, Proofs.Experiments.VCGen.AddLoopVCGen, Proofs.Experiments.VCGen.SHA512VCGen.

Source scan (all own sources, including unbuilt): axiom_decl=1, bv_decide=83, debug_skipKernelTC=5, implemented_by=1, maxHeartbeats_0=2, native_decide=194, sorry=38.
Scope: built declarations only; generated-name and source-option heuristics apply. Semantic vacuity and unverified front ends are outside this audit. Full evidence: summary.json and batch logs.
