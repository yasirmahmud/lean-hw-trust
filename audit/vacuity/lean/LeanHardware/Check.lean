import SourceRefinement
import Refinement
#check @CaseCPU.Bridge.rtl_isa_refinement
#check @CaseCPU.Bridge.rtl_cycle_refinement
#check @CaseCPU.reset_refinement
#print axioms CaseCPU.Bridge.rtl_isa_refinement
#print axioms CaseCPU.reset_refinement
-- (a) reset is the sole explicit hypothesis of the RTL-to-ISA theorem; it is met by a concrete pin value.
example (rf : CaseCPU.Bridge.RF) : ({reset := true, seed := rf} : CaseCPU.Bridge.Pins).reset = true := rfl
-- (c) the reference: ISA transactions applied to the instructions the pipeline retires.
#print CaseCPU.reference
#print CaseCPU.transaction
#check @CaseCPU.drained_refinement
-- Non-degenerate witness for drained_refinement's hypotheses: one valid `addi x1, x0, 1`
-- (0x00100093) followed by idle cycles; no reset, pipeline drained, one instruction accepted.
open CaseCPU in
def prog : List Input := {valid := true, word := 0x00100093#32} :: List.replicate 8 {}
open CaseCPU in
example : ∀ i ∈ prog, i.reset = false := by decide
open CaseCPU in
example : pending (run (initial (fun _ => 0)) prog) = [] := by decide
open CaseCPU in
example : (acceptances (initial (fun _ => 0)) prog).length = 1 := by decide
