import BlaseTest.Rover
-- Lean-MLIR's test axiom Test.Rover.AxBoundedModelCheck is inconsistent.
theorem rover_false : False :=
  absurd (Test.Rover.AxBoundedModelCheck (P := (· = 0)) 0 rfl 1) (by decide)
#print axioms rover_false
