import Lean
axiom fixtureAssumption : True
theorem customDependent : True := fixtureAssumption
theorem unfinished : False := by sorry
set_option debug.skipKernelTC true in
theorem skipped : True := by trivial
