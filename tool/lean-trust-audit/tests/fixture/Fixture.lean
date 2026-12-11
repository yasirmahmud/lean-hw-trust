import Lean
import Std.Tactic.BVDecide
namespace Fixture

theorem kernelOnly : 1 + 1 = 2 := rfl
theorem unfinished : False := by sorry
axiom propClaim : True
theorem propAxiom : True := propClaim
axiom primitive : Nat
theorem uninterpreted : primitive = primitive := rfl
axiom arbitrary.{u} (α : Sort u) : α
theorem arbitrarySort : False := arbitrary False

def ordinary : Nat := 7
theorem native : ordinary = 7 := by native_decide
theorem bitvector (x : BitVec 8) : (x * 7) + x = x <<< 3 := by bv_decide

def replacement : Nat := 7
@[implemented_by replacement] def evaluated : Nat := 7
private def nativePredicate : Bool := evaluated == 7
theorem nativeOverride : nativePredicate = true := by native_decide
inductive Color where
  | red | green | blue
def colorCode (c : Color) : Nat := c.ctorIdx
theorem nativeCtorIdx : colorCode .blue = 2 := by native_decide
set_option debug.skipKernelTC true in
theorem skipped : True := by trivial
theorem skippedDependent : True := skipped
end Fixture
