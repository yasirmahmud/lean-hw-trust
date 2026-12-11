# Lean hardware trust audit

2126 theorems in 246 built modules; 159.9s; exit 1.
Counts: 1919 kernel, 104 bv_decide, 92 native_decide, 0 custom_axiom, 0 kernel_skipped, 11 sorry.
Cross-checks: 128; mismatches: 0. Generated lemmas excluded: 1070.

Non-kernel findings (all affected modules; theorem details in theorems.tsv):

- **bv_decide**: IP.RV32.AMO.Compute (2); IP.RV32.AMO.Decode (1); IP.RV32.Bus.Decoder (3); IP.RV32.CLINT.Decode (11); IP.RV32.CLINT.Timer (3); IP.RV32.CSR.Funct3 (3); IP.RV32.CSR.MIP (10); IP.RV32.CSR.MStatus (16); IP.RV32.CSR.MipSoft (4); IP.RV32.CSR.NewValue (2); IP.RV32.CSR.Sstatus (5); IP.RV32.Decoder.Control (1); IP.RV32.Decoder.Fields (4); IP.RV32.Decoder.ImmGen (6); IP.RV32.Decoder.Opcode (5); IP.RV32.Decoder.System (4); IP.RV32.MMIO.BitNet (1); IP.RV32.MMU.PA (1); IP.RV32.MMU.PTE (4); IP.RV32.MMU.State (8); Sparkle.Verification.Divider.BitProof (8); Sparkle.Verification.RV32Props (2)
- **native_decide**: IP.BitNet.Proof.AttentionBitWidth (6); IP.BitNet.Proof.BitWidthTheorems (7); IP.BitNet.Proof.DotProductCorrectness (14); IP.BitNet.Proof.ElemMulCorrectness (6); IP.BitNet.Proof.ReLUSqCorrectness (6); IP.BitNet.Proof.ResidualCorrectness (6); IP.BitNet.Proof.ScaleCorrectness (5); IP.BitNet.Proof.SoftmaxCorrectness (8); IP.BitNet.Spec.DotProduct (1); Sparkle.Verification.CounterProps (1); Sparkle.Verification.Divider.Correct (4); Sparkle.Verification.PipelineProps (9); Sparkle.Verification.RV32Props (11); Sparkle.Verification.SignalDSLProps (8)
- **sorry**: IP.BitNet.Spec.FixedPoint (4); Sparkle.Verification.CounterProps (1); Sparkle.Verification.ISAProps (6)
- Native code check: 4 auxiliary/use records resolved; reached []; modules: Sparkle.Verification.Divider.Correct.
- Native code check: 11 auxiliary/use records resolved; reached [Sparkle.IP.RV32.ALUOp.ctorIdx]; modules: Sparkle.Verification.RV32Props.
- Native code check: 21 auxiliary/use records resolved; reached [Sparkle.IP.RV32.Opcode.ctorIdx]; modules: Sparkle.Verification.PipelineProps, Sparkle.Verification.RV32Props.
- Native code check: 2 auxiliary/use records resolved; reached [Sparkle.IP.RV32.Opcode.ctorIdx, Sparkle.IP.RV32.ALUOp.ctorIdx]; modules: Sparkle.Verification.PipelineProps, Sparkle.Verification.RV32Props.

Source scan (all own sources, including unbuilt): axiom_decl=6, bv_decide=265, extern_attr=24, implemented_by=21, maxHeartbeats_0=10, native_decide=495, ofReduceBool=5, sorry=24, unsafe_decl=23.
Scope: built declarations only; generated-name and source-option heuristics apply. Semantic vacuity and unverified front ends are outside this audit. Full evidence: summary.json and batch logs.
