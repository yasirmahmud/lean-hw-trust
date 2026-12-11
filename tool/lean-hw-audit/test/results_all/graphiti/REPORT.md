# Lean hardware trust audit

1124 theorems in 125 built modules; 685.9s; exit 1.
Counts: 1041 kernel, 0 bv_decide, 0 native_decide, 2 custom_axiom, 0 kernel_skipped, 81 sorry.
Cross-checks: 92; mismatches: 0. Generated lemmas excluded: 1140.

Non-kernel findings (all affected modules; theorem details in theorems.tsv):

- **custom_axiom**: Graphiti.Core.Graph.ExprLowLemmas (2)
- **sorry**: Graphiti.Core.Graph.Environment (3); Graphiti.Core.Graph.ExprLowLemmas (2); Graphiti.Core.Graph.ModuleLemmas (1); Graphiti.Projects.DeadlockRefinement (1); Graphiti.Projects.Flushability.ConfluentModule (1); Graphiti.Projects.Flushability.FlushedModule (7); Graphiti.Projects.Flushability.JoinRewriteCorrect (9); Graphiti.Projects.Flushability.ModuleRefinement (1); Graphiti.Projects.Liveness.ComposedLiveness (11); Graphiti.Projects.Liveness.StateTransitionLiveness (1); Graphiti.Projects.Noc.CorrectNocProof (3); Graphiti.Projects.Noc.Lemmas (3); Graphiti.Projects.Noc.Spec (6); Graphiti.Projects.Noc.Topology.Torus (3); Graphiti.Projects.Noc.Utils (29)
- Axiom `Graphiti.ExprLow.AssocList.bijectivePortRenaming_inverse`: Graphiti.Core.Graph.ExprLowLemmas.

Source scan (all own sources, including unbuilt): axiom_decl=1, implemented_by=2, maxHeartbeats_0=3, sorry=155, unsafe_decl=1.
Scope: built declarations only; generated-name and source-option heuristics apply. Semantic vacuity and unverified front ends are outside this audit. Full evidence: summary.json and batch logs.
