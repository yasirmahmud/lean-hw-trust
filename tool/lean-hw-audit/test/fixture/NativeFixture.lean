import Lean

def replacement : Nat := 7
@[implemented_by replacement] def evaluated : Nat := 7
private def nativePredicate : Bool := evaluated == 7
theorem nativeOverride : nativePredicate = true := by native_decide
