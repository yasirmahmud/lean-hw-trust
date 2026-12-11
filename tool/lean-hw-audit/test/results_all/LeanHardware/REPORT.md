# Lean hardware trust audit

4632 theorems in 126 built modules; 163.8s; exit 2.
Counts: 3339 kernel, 85 bv_decide, 1208 native_decide, 0 custom_axiom, 0 kernel_skipped, 0 sorry.
Cross-checks: 357; mismatches: 0. Generated lemmas excluded: 4270.

Non-kernel findings (all affected modules; theorem details in theorems.tsv):

- **bv_decide**: AcceptCircuit (1); ControlCircuit (1); DecodeFields (3); DecoderCircuit (2); DispatchCircuit (1); Events (1); Forwarding (2); MemAcceptRefinement (2); MemControlCircuit (3); MemDecoderCircuit (2); MemDispatchRelation (1); MemExecuteCircuit (1); MemFrontCircuit (2); MemIssueCircuit (11); MemMemoryCircuit (2); MemMemoryCommit (1); MemNativeLanes (11); MemOutputRefinement (1); MemRawBridge (5); MemRawProof (3); MemRelation (8); MemStageRefinement (1); MemStorageCircuit (6); MemWordRefinement (4); Physical (1); RawCPU (2); StorageCircuit (6); WordMath (1)
- **native_decide**: AcceptCircuit (4); DecodeFields (2); DecoderTable (2); DispatchCircuit (1); Events (21); ImportCertificate (2); MemAcceptRefinement (4); MemCircuitRefinement (5); MemDecode (3); MemDecodeFields (3); MemDispatchRelation (3); MemFrontCircuit (1); MemMemoryCommit (1); MemNativeLanes (4); MemNativeMemory (2); MemNativeStore (5); MemNetlistStep (16); MemOutputRefinement (9); MemPortRefinement (11); MemStageRefinement (3); MemTraceRefinement (2); MemoryShallow (732); NativeCertificate (1); NetlistStep (20); PacketPC (1); Shallow (343); SourceRefinement (7)

Source scan (all own sources, including unbuilt): bv_decide=92, native_decide=6.
Scope: built declarations only; generated-name and source-option heuristics apply. Semantic vacuity and unverified front ends are outside this audit. Full evidence: summary.json and batch logs.
